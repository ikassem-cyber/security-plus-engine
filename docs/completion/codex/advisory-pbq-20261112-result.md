Snapshot: **snap-advp-20261112**. Advisory review only; no mastery-audit cycle consumed. No files were modified, no git writes occurred, and `data/user/` was not accessed. All 28 checked manifest entries matched.

Reviewed all keyed answers, explanations and debriefs across **24 PBQs / 65 tasks**. In both grading modes, every reference response earned full marks and every empty response earned zero. Each of 65 task-specific misconception responses lost credit. Additional probes exposed the exceptions below.

All declared objective assignments are thematically appropriate against the [CompTIA SY0-701 objectives](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf); concept tags were also checked. No separate objective-placement defect was established.

PBQ-0001: WRONG — Objectives 4.5/3.2/2.5 fit; forbidden additional HTTPS access earns full credit.
PBQ-0004: DEBATABLE — Objectives 4.1/3.2 fit; TACACS+ payload protection needs a secure-transport assumption.
PBQ-0009: CORRECT — Objective 5.6 fits; keys, feedback and scoring probes passed.
PBQ-0014: DEBATABLE — Objectives 3.3/4.5 fit; token-security claims require implementation constraints.
PBQ-0015: WRONG — Objectives 2.4/4.8/4.5 fit; containment and virus explanations contain factual errors.
PBQ-0018: CORRECT — Objective 4.6 fits; keys, feedback and scoring probes passed.
PBQ-0024: WRONG — Objective 4.8 fits; destroying volatile evidence before collection receives excessive credit.
PBQ-0025: CORRECT — Objective 4.5 fits; SPF, DKIM and strict/relaxed DMARC alignment keys verified.
PBQ-0033: CORRECT — Objectives 3.3/4.4 fit; DLP classifications, tuning and feedback verified.
PBQ-0040: CORRECT — Objectives 4.9/2.4 fit; event interpretation and timestamp ordering verified.
PBQ-0046: WRONG — Objectives 1.4/4.5/2.4 fit; a defensible configuration is rejected and TLS feedback overgeneralizes.
PBQ-0054: DEBATABLE — Objective 5.1 fits; the hierarchy rule conflicts with the treatment of X3.
PBQ-0055: DEBATABLE — Objectives 3.1/3.2 fit; internet reachability is asserted without application ingress rules.
PBQ-0057: CORRECT — Objective 4.1 fits; independently recomputed answers are 2 and 20261116.
PBQ-0058: DEBATABLE — Objectives 5.4/5.5/5.3 fit; regulatory filing requirements are insufficiently specified.
PBQ-0061: CORRECT — Objectives 5.4/5.1 fit; roles, monitoring deadlines and consequences verified.
PBQ-0065: WRONG — Objectives 2.5/4.1 fit; rules violating the explicit host-firewall scope earn full credit.
PBQ-0066: CORRECT — Objectives 4.1/3.1 fit; keys respect the stated OT availability constraints.
PBQ-0067: WRONG — Objective 4.5 fits; the reference rules leave a DNS-filter bypass.
PBQ-0069: WRONG — Objective 4.2 fits; sanitizing retained data before archiving receives excessive credit.
PBQ-0070: CORRECT — Objective 4.4 fits; validation, tuning and monitoring keys verified.
PBQ-0072: CORRECT — Objective 4.7 fits; use-case and design-risk keys verified.
PBQ-0074: CORRECT — Objective 4.8 fits; exercise and corrective-action keys verified.
PBQ-0079: CORRECT — Objectives 4.1/1.3 fit; application-security and deployment-review keys verified.

**ADVP-01 — high — OPEN: Undisclosed firewall exception overrides least privilege**

**PBQ-0001 / T2.** The constraints require blocking every connection not required. Nevertheless, `permitted_extra_allows` silently permits five additional paths to `web_server:HTTPS`.

Own probe: prepend `allow mail_relay web_server https` to the seven reference rules:

```text
partial: T2=8/8, status=correct, PBQ=10/10
strict:  T2=8/8
```

Changing the reference HTTPS rule’s source from `internet` to `any` also earns 8/8. Public availability does not override this scenario’s explicit inter-zone policy. [NIST SP 800-41r1, §4.1](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-41r1.pdf) supports denying traffic not expressly permitted.

**Exact correction:** remove the source-widening exemption and the five `permitted_extra_allows`; add deny tests for those five paths. Alternatively, expressly authorize those paths in the learner-visible requirements.

**ADVP-02 — medium — OPEN: Native TACACS+ is presented as sufficient payload protection**

**PBQ-0004 / T2 / netadmin explanation.** The requirement calls for protection of the whole AAA payload. The explanation credits native TACACS+ body protection without qualifying its security limitations. [RFC 8907, §10.1](https://www.rfc-editor.org/rfc/rfc8907.html#section-10.1) describes its mechanism as obfuscation lacking modern integrity, privacy and replay protection.

**Exact correction:** add the constraint “AAA traffic traverses an authenticated IPsec tunnel; select the AAA protocol independently of transport protection.” Replace the explanation with: “TACACS+ supports separate AAA and per-command authorization. Its native body obfuscation is insufficient transport security; the IPsec tunnel protects the exchange.”

**ADVP-03 — medium — OPEN: Token properties are asserted without specifying token design**

**PBQ-0014 / T3 / S1 and explanation.** “Tokens have no mathematical relationship” and stolen tokens “expose nothing” are overbroad. PCI SSC explicitly recognizes cryptographic as well as non-cryptographic tokenization. [PCI SSC Tokenization Product Security Guidelines, pp. 6–7](https://listings.pcisecuritystandards.org/documents/Tokenization_Product_Security_Guidelines.pdf).

**Exact correction:** specify: “The pharmacy uses random, non-cryptographic reference tokens. Only its authenticated billing service can redeem them; analytics systems cannot detokenize them or initiate charges.” Replace S1’s explanation with: “These reference tokens reduce PAN exposure because the downstream systems lack access to the vault and redemption service.”

**ADVP-04 — medium — OPEN: Disabling an account is incorrectly said to stop running encryption**

**PBQ-0015 / T2 / K2 explanation.** Disabling `svc_scan` does not necessarily stop an already-running local ransomware process. Windows services execute using an access token attached to their process after logon. [Microsoft service-account documentation](https://learn.microsoft.com/en-us/windows/win32/services/service-user-accounts).

**Exact correction:** replace K2 with “Disable `svc_scan`, revoke its active sessions, and use EDR to stop the malicious encryption process while preserving relevant evidence as feasible.” Explain separately that account disablement prevents new authentication and does not itself terminate existing processes.

**ADVP-05 — low — OPEN: Virus propagation is incorrectly made dependent on user action**

**PBQ-0015 / T1 / I5 explanation.** The worm key is correct, but “a virus needs … user action to spread” is an absolute that does not hold. Virus code can execute through infected boot code or automatically executed host programs. [NIST SP 800-83, §§2.1 and 2.10](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-83.pdf).

**Exact correction:** replace that clause with: “A virus replicates by infecting host code or files and executes when that host code runs; this exhibit instead shows autonomous network propagation.”

**ADVP-06 — high — OPEN: Destructive ordering receives excessive partial credit**

**PBQ-0024 / T1; PBQ-0069 / T3.** Pairwise ordering credit does not enforce prerequisites whose violation destroys the required evidence or retained data.

Own probes, with other tasks answered correctly:

```text
PBQ-0024 T1: S1,S3,S2,S4,S5,S6,S7
shutdown before RAM capture
task=2.7143/3; PBQ=13.7143/14

PBQ-0069 T3: s1,s4,s3,s2,s5,s6
sanitize before retained-file archive
task=1.8/3; PBQ=9.8/11
```

The first earns approximately 90.5% of the task after losing its volatile evidence. NIST explains that opportunities to collect volatile data disappear at shutdown. [NIST SP 800-86, §5.2.1.3](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-86.pdf). The second violates the PBQ’s explicit retention prerequisite.

**Exact correction:** add enforced critical precedence pairs: `S2 before S3` for PBQ-0024 and `s2 before s4` for PBQ-0069. A violated pair should zero the order task and explain the irreversible loss.

**ADVP-07 — medium — OPEN: TLS 1.3-only configuration is defensible but rejected**

**PBQ-0046 / T2 / N01.** “Only TLS 1.2 and TLS 1.3 may be offered” excludes other versions; it does not require offering both. The explanation introduces TLS 1.2-only clients absent from the scenario.

Own probe, changing only `N01` to `proto13`:

```text
partial: T2=4.4444/5; PBQ=11.4444/12
strict:  T2=0/5
```

The dispute follows directly from the written policy; TLS version negotiation is described in [RFC 8446, §4.2.1](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.2.1).

**Exact correction:** add “Both TLS 1.2 and TLS 1.3 must remain enabled because supported warehouse clients require TLS 1.2.” Otherwise accept both `proto` and `proto13` for N01.

**ADVP-08 — medium — OPEN: TLS 1.3 is incorrectly said always to use ephemeral key exchange**

**PBQ-0046 / T1 / S03 explanation.** TLS 1.3 cipher suites specify AEAD and hashing, not an unconditional ephemeral key exchange. PSK-only `psk_ke` exists and does not provide forward secrecy. [RFC 8446, §4.2.9 and Appendix E.1](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.2.9).

**Exact correction:** replace the explanation with: “Compliant: the scan reports X25519 ephemeral key exchange and an AEAD cipher. The scenario also expressly states that this proxy’s TLS 1.3 connections use ephemeral exchange.”

**ADVP-09 — medium — OPEN: Hierarchy conflict is treated inconsistently**

**PBQ-0054 / T2 / x3.** X2 requires TLS 1.2 with one suite; X3 permits TLS 1.3. Under the stated rule forbidding weaker or contradictory lower documents, X3 conflicts with the policy as currently written. Its explanation nevertheless calls it unconditionally non-defective.

Own probe, adding `x3` to the reference selection:

```text
T2=3.2/4; PBQ=11.2/12; strict T2=0/4
```

**Source:** the PBQ’s hierarchy constraint and X2/X3 exhibits; objective 5.1 is appropriate.

**Exact correction:** amend the prompt to ask which excerpt should change to resolve each conflict while preserving the charter’s policy/standard division. Explain that X3 becomes compliant after X2 is rewritten as policy-level intent.

**ADVP-10 — medium — OPEN: Public addressing is equated with permitted inbound access**

**PBQ-0055 / T2 / D03–D04 explanations.** A public address plus an internet-gateway route does not establish that unsolicited inbound traffic is allowed. Application security-group and ACL rules are not supplied. AWS explicitly requires traffic to pass the associated security-group rules. [AWS VPC security groups](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html).

Own probe omitting D04 from the reference selection:

```text
T2=3.3333/4; PBQ=11.3333/12
```

**Exact correction:** add an exhibit stating that `sg-app` permits the application listening port from `0.0.0.0/0` and its ACL permits that traffic. Explain that this ingress permission, combined with D03/D04, establishes the prohibited reachability.

**ADVP-11 — medium — OPEN: Disclosure is conflated with certification of compliance**

**PBQ-0058 / T1 O3, T2 O3 and debrief.** The regulator is unnamed, yet the PBQ asserts that disclosing failed controls with a remediation plan is “compliant” certification. Accurate filing and compliance with the underlying controls are different matters.

For example, NYDFS distinguishes a Certification of Material Compliance from an Acknowledgment of Noncompliance and specifies their signatories. This example does not establish which regime applies to Quayside. [NYDFS submission requirements](https://www.dfs.ny.gov/cybersecurity/submissions).

**Exact correction:** name the governing regime. If using NYDFS, state that the failures constitute material noncompliance; key an Acknowledgment of Noncompliance identifying deficiencies and remediation dates, with the required executive and CISO signatures. State that filing accurately does not itself remediate the controls.

**ADVP-12 — medium — OPEN: Host-firewall scope constraint is not enforced**

**PBQ-0065 / T1.** Every rule must explicitly name `cat01` as source or destination. A learner applying the misconception that this host firewall controls other systems can violate that requirement and receive full marks.

Own probe: prepend `deny internet db_srv postgres` to the reference rules:

```text
partial: T1=6/6, status=correct, PBQ=13/13
strict:  T1=6/6
```

**Source:** the explicit task constraint; host versus network firewall scope is consistent with [NIST SP 800-41r1, §2.8](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-41r1.pdf).

**Exact correction:** add a task property such as `required_host: "cat01"` and reject any submitted row whose source and destination both differ from that value, including deny rows.

**ADVP-13 — high — OPEN: Reference firewall rules permit DNS-filter bypass**

**PBQ-0067 / T2 / reference rule 8 and F08.** `allow iot internet https` permits arbitrary external HTTPS destinations, including a DNS-over-HTTPS resolver. It cannot enforce the requirement that only the designated resolver sends DNS externally or limit IoT HTTPS to vendor services.

Own probe:

```text
flow={source:iot, destination:internet, service:https}
evaluate_flow(reference)=allow, matched_rule=8
T2=6/6; PBQ=13/13
```

DoH carries DNS inside HTTPS, including through port 443. [RFC 8484, §§4 and 8.1](https://www.rfc-editor.org/rfc/rfc8484.html).

**Exact correction:** add concrete `vendor_cloud` and `upstream_dns` destinations. Restrict IoT HTTPS to `vendor_cloud` and resolver DNS to `upstream_dns`; deny and test their corresponding paths to the remaining `internet` destination, including an external DoH endpoint.

**ADVP-14 — low — OPEN: Dominant “no change” answer provides substantial credit without diagnosis**

**PBQ-0055 / T3.** Six of twelve rows use `f_none`. Selecting it for every row earns half the task without identifying a configuration error.

Own probe:

```text
all twelve responses=f_none
T3=2/4
```

This is an answer-distribution cue under the documented scoring policy.

**Exact correction:** make D09 incorrectly allow TCP 5432 from `0.0.0.0/0`, and D12 place both database instances in zone a. Add distinct fixes for restricting database ingress to `sg-app` and moving the standby to zone b; update T2/T3 and explanations accordingly.

Arithmetic verification also confirmed the displayed /23 subnet aggregation, 46 failed logons, HSTS second counts, governance deadlines and the invalid Luhn example. PBQ-0058 now contains no numeric task; the prior audit’s date-arithmetic criticism is stale.

Summary: **24 PBQs — 12 CORRECT, 5 DEBATABLE, 7 WRONG. 14 OPEN findings — 0 critical, 3 high, 9 medium, 2 low.**

**Overall verdict: FAIL**