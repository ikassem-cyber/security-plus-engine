# CX-8 second pass: UNVERIFIED definitions (W-CX8U, 2026-11-09)

AI-agent second-pass source search for the **128** definitions left UNVERIFIED by the first pass (`d1..d5-verification.json`, which are unchanged). It looked for public primary sources the first pass had not used. Full records: `unverified-pass2.json`. No curriculum, question or learner file was edited. This is not SME/human verification.

## Summary

| Pass-2 status | Count |
|---|---|
| VERIFIED | 7 |
| PARTIALLY VERIFIED | 26 |
| CONTRADICTED | 0 |
| UNVERIFIED | 95 |

- Upgraded from UNVERIFIED: **33** (7 VERIFIED, 26 PARTIALLY VERIFIED). No source CONTRADICTED any definition.
- Quote-match failures: 0. Every quote was matched by script against the fetched text, and any unmatched quote would have forced UNVERIFIED.
- Status rules are the same as pass 1. One extra rule: evidence that comes only from vendor product documentation (Microsoft Learn, AWS, systemd) is capped at PARTIALLY VERIFIED.
- Source caveats: SP 800-30 (2002) is **withdrawn**, and its preventive/detective/recovery taxonomy is historical NIST text. NIST IR 8496 is an **initial public draft**. The statutes (18 U.S.C. 1831, 15 U.S.C. 6821, FRCP 37(e)) are US-specific and narrower than the exam terms.

## Still UNVERIFIED, by reason

| Reason | Count | Meaning |
|---|---|---|
| no_primary_source_located | 18 | General term; pass 2 located no inspectable primary-source definition. |
| candidate_source_inaccessible | 8 | A likely official source exists but refused automated fetch (403/login/503); not inspected, so nothing is claimed. |
| comptia_label_no_primary_definition | 65 | CompTIA SY0-701 heading/label term; no public primary source defines it as a term. Needs an explicit limitation in the lesson, not a source. |
| context_only_no_definition | 4 | Inspected primary sources use the term without defining it. |

**CompTIA-specific terms (no primary definition exists):** these need an explicit lesson limitation such as "CompTIA SY0-701 exam term; no primary-source definition". A made-up citation is not acceptable. Concepts:

1.3-C02 Ownership, 1.3-C10 Restricted activities, 1.3-C15 Dependencies, 1.3-C16 Updating diagrams, 2.1-C15 Philosophical/political beliefs, 2.1-C16 Ethical, 2.1-C17 Revenge, 2.1-C18 Disruption/chaos, 2.1-C19 War, 2.2-C12 Wired, 2.3-C08 Cloud-specific, 2.4-C10 Physical brute force, 2.4-C12 Environmental, 2.4-C20 Malicious code, 2.4-C34 Blocked content, 2.4-C37 Resource inaccessibility, 2.4-C38 Out-of-cycle logging, 3.1-C06 Centralized vs. decentralized, 3.1-C23 Cost, 3.1-C24 Responsiveness, 3.1-C26 Ease of deployment, 3.1-C28 Ease of recovery, 3.1-C31 Power, 3.1-C32 Compute, 3.2-C04 Connectivity, 3.2-C29 Selection of effective controls, 3.3-C04 Legal information, 3.3-C10 Restricted, 3.4-C09 People, 4.4-C02 Applications, 4.4-C03 Infrastructure, 4.7-C05 Ticket creation, 4.7-C06 Escalation, 4.7-C07 Enable/disable services and access, 4.7-C10 Efficiency/time saving, 4.7-C12 Standard infrastructure configurations, 4.7-C13 Secure scaling, 4.7-C14 Employee retention, 4.7-C15 Reaction time, 4.7-C16 Workforce multiplier, 4.7-C17 Complexity, 4.7-C18 Cost, 4.7-C21 Ongoing supportability, 5.1-C17 Regulatory, 5.1-C18 Legal, 5.1-C19 Industry, 5.1-C20 Local/regional, 5.1-C21 National, 5.1-C22 Global, 5.1-C25 Government entities, 5.2-C05 Ad hoc, 5.2-C06 Recurring, 5.2-C07 One-time, 5.2-C21 Expansionary, 5.2-C22 Conservative, 5.2-C23 Neutral, 5.2-C26 Exemption, 5.3-C03 Evidence of internal audits, 5.4-C01 Internal reporting, 5.4-C06 Loss of license, 5.4-C07 Contractual impacts, 5.4-C12 Local/regional law, 5.4-C13 National law, 5.5-C05 Regulatory, 5.6-C04 Risky

**Inaccessible candidate sources (retry with human/browser access):** DoD UFC 4-021-02 (1.2 lighting and sensors), NSA Network Infrastructure Security Guide and the Cisco IOS hardening guide (4.1 switches and routers), the Wi-Fi Alliance WPA3 specification (login-gated). These returned 403, a login page or a 503, so nothing is claimed from them.

## Ambiguity flagged

- **4.6-C14 Rule-based access control:** RFC 4949/ISO 7498-2 define a rule-based security policy as "global rules ... imposed for all users", but say those rules usually compare resource sensitivity with user attributes, which is a label-based, MAC-like sense. The lesson says the rules apply "regardless of who the user is", the firewall-ACL sense. The two sources use the term differently. This is not a contradiction, but it needs independent adjudication before it underpins an answer key.
- **4.3-C20 / 5.2-C16 Exposure factor:** the first-pass terminology disagreement with NISTIR 8286 stands; no new source was found.

## Upgraded records

| Concept | Name | Pass-2 status | Main source(s) | Items mapped |
|---|---|---|---|---|
| 1.1-C05 | Preventive controls | VERIFIED | NIST SP 800-30 | 5 |
| 1.1-C06 | Deterrent controls | PARTIALLY VERIFIED | NISTIR 8286 | 7 |
| 1.1-C07 | Detective controls | VERIFIED | NIST SP 800-30; NIST SP 800-153 | 7 |
| 1.1-C08 | Corrective controls | PARTIALLY VERIFIED | NIST SP 800-30 | 6 |
| 1.3-C07 | Maintenance window | PARTIALLY VERIFIED | NIST SP 800-128; NIST SP 800-82 Rev. 3; NIST SP 800-115 | 6 |
| 1.3-C12 | Service restart | PARTIALLY VERIFIED | systemctl(1) man page | 5 |
| 1.4-C42 | Obfuscation | PARTIALLY VERIFIED | ATT&CK Enterprise T1027 | 6 |
| 2.1-C02 | Unskilled attacker | VERIFIED | RFC 4949; NIST SP 800-83 Rev. 1 | 7 |
| 2.1-C05 | Organized crime | PARTIALLY VERIFIED | NIST SP 800-12 Rev. 1 | 7 |
| 2.1-C06 | Shadow IT | VERIFIED | NIST SP 800-124 Rev. 2 | 8 |
| 2.1-C11 | Espionage | PARTIALLY VERIFIED | 18 U.S.C. 1831; NIST SP 800-12 Rev. 1 | 7 |
| 2.1-C13 | Blackmail | PARTIALLY VERIFIED | NIST SP 800-12 Rev. 1; RFC 4949 | 7 |
| 2.2-C25 | Pretexting | PARTIALLY VERIFIED | 15 U.S.C. 6821 | 6 |
| 2.3-C13 | Legacy | PARTIALLY VERIFIED | NIST SP 800-82 Rev. 3; RFC 4949 | 6 |
| 2.4-C11 | RFID cloning | PARTIALLY VERIFIED | NIST SP 800-98 | 8 |
| 2.5-C13 | Hardening encryption | VERIFIED | RFC 9325 (BCP 195); NIST SP 800-52 Rev. 2; NIST SP 800-113 | 7 |
| 3.3-C23 | Obfuscation | PARTIALLY VERIFIED | ATT&CK Enterprise T1027 | 7 |
| 4.1-C03 | Deploy baseline | PARTIALLY VERIFIED | Microsoft Learn: Windows security baselines | 6 |
| 4.1-C09 | Cloud infrastructure | PARTIALLY VERIFIED | AWS IAM User Guide: Security best practices in IAM | 8 |
| 4.1-C15 | Site surveys | PARTIALLY VERIFIED | NIST SP 800-48 Rev. 1 | 6 |
| 4.1-C16 | Heat maps | PARTIALLY VERIFIED | NIST SP 800-48 Rev. 1 | 8 |
| 4.1-C30 | Static code analysis | VERIFIED | CWE-269: Improper Privilege Management (Detection Methods section); NIST SP 800-218 | 6 |
| 4.2-C03 | Classification | PARTIALLY VERIFIED | NIST IR 8496 ipd | 5 |
| 4.5-C08 | Agent-based filtering | PARTIALLY VERIFIED | Microsoft Learn: Web content filtering (Microsoft Defender for Endpoint) | 5 |
| 4.5-C10 | URL scanning | PARTIALLY VERIFIED | Microsoft Learn: Safe Links in Microsoft Defender for Office 365 | 6 |
| 4.5-C11 | Content categorization | PARTIALLY VERIFIED | Microsoft Learn: Web content filtering (Microsoft Defender for Endpoint) | 6 |
| 4.5-C23 | Email gateway | PARTIALLY VERIFIED | Microsoft Learn: Exchange Online Protection (EOP) overview | 7 |
| 4.5-C27 | EDR/XDR | PARTIALLY VERIFIED | Microsoft Learn: Overview of endpoint detection and response capabilities (Defender for Endpoint); Microsoft Learn: What is Microsoft Defender XDR? | 8 |
| 4.5-C28 | User behavior analytics | PARTIALLY VERIFIED | Microsoft Learn: Microsoft Sentinel User and Entity Behavior Analytics (UEBA) | 8 |
| 4.6-C14 | Rule-based | PARTIALLY VERIFIED | RFC 4949 | 6 |
| 4.6-C36 | Privileged access management tools | PARTIALLY VERIFIED | Microsoft Learn: What is Microsoft Entra Privileged Identity Management? | 8 |
| 4.8-C13 | Legal hold | PARTIALLY VERIFIED | Federal Rules of Civil Procedure; Microsoft Learn: Create eDiscovery holds in an eDiscovery case | 6 |
| 4.8-C18 | E-discovery | VERIFIED | NIST SP 800-144; Microsoft Learn: Learn about eDiscovery | 7 |

## By objective

| Objective | VERIFIED | PARTIALLY | CONTRADICTED | UNVERIFIED |
|---|---|---|---|---|
| 1.1 | 2 | 2 | 0 | 1 |
| 1.2 | 0 | 0 | 0 | 5 |
| 1.3 | 0 | 2 | 0 | 5 |
| 1.4 | 0 | 1 | 0 | 0 |
| 2.1 | 2 | 3 | 0 | 6 |
| 2.2 | 0 | 1 | 0 | 1 |
| 2.3 | 0 | 1 | 0 | 1 |
| 2.4 | 0 | 1 | 0 | 7 |
| 2.5 | 1 | 0 | 0 | 0 |
| 3.1 | 0 | 0 | 0 | 9 |
| 3.2 | 0 | 0 | 0 | 2 |
| 3.3 | 0 | 1 | 0 | 4 |
| 3.4 | 0 | 0 | 0 | 1 |
| 4.1 | 1 | 4 | 0 | 6 |
| 4.2 | 0 | 1 | 0 | 0 |
| 4.3 | 0 | 0 | 0 | 3 |
| 4.4 | 0 | 0 | 0 | 2 |
| 4.5 | 0 | 6 | 0 | 0 |
| 4.6 | 0 | 2 | 0 | 1 |
| 4.7 | 0 | 0 | 0 | 13 |
| 4.8 | 1 | 1 | 0 | 0 |
| 5.1 | 0 | 0 | 0 | 7 |
| 5.2 | 0 | 0 | 0 | 9 |
| 5.3 | 0 | 0 | 0 | 3 |
| 5.4 | 0 | 0 | 0 | 5 |
| 5.5 | 0 | 0 | 0 | 3 |
| 5.6 | 0 | 0 | 0 | 1 |

## All 128 records

| Concept | Name | Pass-2 status | Reason / note |
|---|---|---|---|
| 1.1-C05 | Preventive controls | VERIFIED | Matches the withdrawn SP 800-30 (2002). Rev. 1 (2012) does not repeat this taxonomy; the definition is historical NIST text, not current NIST guidance. |
| 1.1-C06 | Deterrent controls | PARTIALLY VERIFIED | NISTIR 8286 uses 'deterrent controls' with examples (warning banners, threat of prosecution) that fit 'discourage ... likely to have consequences', but gives no defini... |
| 1.1-C07 | Detective controls | VERIFIED | Identify/record/alert matched (warn, audit trails, monitoring, alerting); timing 'during or after' matched (attempted violations; after-the-fact). SP 800-30 (2002) is ... |
| 1.1-C08 | Corrective controls | PARTIALLY VERIFIED | Withdrawn SP 800-30 (2002) calls these 'recovery' (and containment) controls, not 'corrective controls'; act-after-event and restore matched, the term itself is not. |
| 1.1-C10 | Directive controls | UNVERIFIED (no_primary_source_located) | Pass 2 found no primary-source definition of 'directive control' (not in withdrawn SP 800-30, NISTIR 8286, RFC 4949). Term is used in audit/certification literature th... |
| 1.2-C27 | Lighting | UNVERIFIED (candidate_source_inaccessible) | Candidate official source (DoD Unified Facilities Criteria) refused automated fetch; not inspected. No NIST/IETF definition of security lighting. |
| 1.2-C29 | Infrared sensors | UNVERIFIED (candidate_source_inaccessible) | Sensor-physics claims need a physical-security engineering source; DoD UFC 4-021-02 refused automated fetch. |
| 1.2-C30 | Pressure sensors | UNVERIFIED (candidate_source_inaccessible) | As 1.2-C29. |
| 1.2-C31 | Microwave sensors | UNVERIFIED (candidate_source_inaccessible) | As 1.2-C29 (Doppler claim unverified). |
| 1.2-C32 | Ultrasonic sensors | UNVERIFIED (candidate_source_inaccessible) | As 1.2-C29. |
| 1.3-C02 | Ownership | UNVERIFIED (comptia_label_no_primary_definition) | Change-management 'ownership' is CompTIA/ITSM framing; ITIL is not a public primary source. SP 800-128 discusses change roles but does not define ownership. |
| 1.3-C07 | Maintenance window | PARTIALLY VERIFIED | Scheduled window for approved changes and low-utilization timing matched; 'pre-agreed' and 'chosen to minimise business impact' only implied. |
| 1.3-C10 | Restricted activities | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA change-management heading; no primary definition. |
| 1.3-C12 | Service restart | PARTIALLY VERIFIED | Stop-then-start matched (Linux systemd). Why (change takes effect) and the interruption to users are not stated in the inspected text. |
| 1.3-C13 | Application restart | UNVERIFIED (no_primary_source_located) | No vendor-neutral primary source; operational description only. |
| 1.3-C15 | Dependencies | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA change-management heading; generic term, no primary definition in change-management context. |
| 1.3-C16 | Updating diagrams | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA change-management heading; SP 800-53r5 searched for 'diagram' with no usable text. |
| 1.4-C42 | Obfuscation | PARTIALLY VERIFIED | ATT&CK supports the general meaning (harder to discover/analyse) but in the adversary sense. The SY0-701 grouping (steganography, tokenization, masking) comes from the... |
| 2.1-C02 | Unskilled attacker | VERIFIED | Matches. RFC 4949 marks 'script kiddy' deprecated slang (D); 'unskilled attacker' is the CompTIA term. 'Services' is an illustrative extension (toolkits). |
| 2.1-C03 | Hacktivist | UNVERIFIED (context_only_no_definition) | SP 800-150 only uses 'hacktivist group' in a DDoS scenario; no definition located. |
| 2.1-C05 | Organized crime | PARTIALLY VERIFIED | Financial motive matched. Specialised roles, shared services and money-laundering networks not in the inspected text. |
| 2.1-C06 | Shadow IT | VERIFIED | Matches. First pass did not use SP 800-124 Rev. 2 for this concept. |
| 2.1-C11 | Espionage | PARTIALLY VERIFIED | Statutory 'economic espionage' (trade secrets for a foreign power) matches the IP/advantage part; general espionage (state secrets, competitive) not defined by an insp... |
| 2.1-C13 | Blackmail | PARTIALLY VERIFIED | Coercion to pay under threat (extortion) matched; 'most often release of embarrassing/sensitive information' not matched. RFC 4949 lists blackmail only as a motivation. |
| 2.1-C15 | Philosophical/political beliefs | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 motivation label. |
| 2.1-C16 | Ethical | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 motivation label. |
| 2.1-C17 | Revenge | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 motivation label. |
| 2.1-C18 | Disruption/chaos | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 motivation label. |
| 2.1-C19 | War | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 motivation label. |
| 2.2-C12 | Wired | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA threat-vector label. |
| 2.2-C25 | Pretexting | PARTIALLY VERIFIED | Obtaining information by false pretenses matched (GLBA, financial-institution scope only). The statute does not use the word 'pretexting' in the inspected text; the 'b... |
| 2.3-C08 | Cloud-specific | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA vulnerability-type heading. |
| 2.3-C13 | Legacy | PARTIALLY VERIFIED | Still in use and lacking modern security features matched. RFC 4949's sense (frozen while a successor is developed) is narrower than the lesson; not a contradiction. |
| 2.4-C05 | Bloatware | UNVERIFIED (no_primary_source_located) | No primary-source definition located. |
| 2.4-C10 | Physical brute force | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA physical-attack label. |
| 2.4-C11 | RFID cloning | PARTIALLY VERIFIED | Cloning a tag and badge impersonation matched. 'Copying the data onto another device' and NFC are not spelled out. |
| 2.4-C12 | Environmental | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA physical-attack label; SP 800-98 'environmental threats' are natural conditions, not attacks. |
| 2.4-C20 | Malicious code | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA network-attack grouping. |
| 2.4-C34 | Blocked content | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA indicator label. |
| 2.4-C37 | Resource inaccessibility | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA indicator label. |
| 2.4-C38 | Out-of-cycle logging | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA indicator label. |
| 2.5-C13 | Hardening encryption | VERIFIED | Configure strong current cryptography and disable weak protocols/algorithms/cipher suites matched (TLS examples). |
| 3.1-C05 | On-premises | UNVERIFIED (no_primary_source_located) | SP 800-145 uses 'on or off premises' without defining it; no other primary definition. |
| 3.1-C06 | Centralized vs. decentralized | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA architecture-consideration heading. |
| 3.1-C12 | Embedded systems | UNVERIFIED (no_primary_source_located) | No primary definition; RFC 4949 defines only 'embedded cryptography'. ThreadX docs say 'deeply embedded applications' without defining embedded systems. |
| 3.1-C23 | Cost | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA architecture-consideration heading. |
| 3.1-C24 | Responsiveness | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA architecture-consideration heading. |
| 3.1-C26 | Ease of deployment | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA architecture-consideration heading. |
| 3.1-C28 | Ease of recovery | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA architecture-consideration heading. |
| 3.1-C31 | Power | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA architecture-consideration heading. |
| 3.1-C32 | Compute | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA architecture-consideration heading. |
| 3.2-C04 | Connectivity | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA infrastructure-consideration heading. |
| 3.2-C29 | Selection of effective controls | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA infrastructure-consideration heading. |
| 3.3-C01 | Regulated | UNVERIFIED (context_only_no_definition) | NIST IR 8496 ipd says compliance staff know the legal and regulatory requirements for each classification, but does not define 'regulated data'. |
| 3.3-C04 | Legal information | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA data-type label. |
| 3.3-C05 | Financial information | UNVERIFIED (context_only_no_definition) | NIST IR 8496 ipd lists 'financial records' as an example classification only; no definition. |
| 3.3-C10 | Restricted | UNVERIFIED (comptia_label_no_primary_definition) | Organisation-specific classification label; no universal primary definition. |
| 3.3-C23 | Obfuscation | PARTIALLY VERIFIED | General meaning (harder to analyse/understand) matched in the adversary sense only; see 1.4-C42. |
| 3.4-C09 | People | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA capacity-planning dimension. |
| 4.1-C03 | Deploy baseline | PARTIALLY VERIFIED | Group Policy delivery of baselines matched for Windows. CM tools, MDM and golden images not matched. Vendor documentation describes the vendor's product, not a vendor-... |
| 4.1-C06 | Workstations | UNVERIFIED (no_primary_source_located) | No workstation-specific primary hardening source inspected in pass 2. |
| 4.1-C07 | Switches | UNVERIFIED (candidate_source_inaccessible) | NSA Network Infrastructure Security Guide and Cisco IOS hardening guide refused automated fetch. |
| 4.1-C08 | Routers | UNVERIFIED (candidate_source_inaccessible) | As 4.1-C07. |
| 4.1-C09 | Cloud infrastructure | PARTIALLY VERIFIED | IAM claims (least privilege, MFA, root protection) matched for AWS. Guardrails, network controls, encryption, logging and the shared-responsibility framing were not ma... |
| 4.1-C12 | Embedded systems | UNVERIFIED (no_primary_source_located) | As 3.1-C12. |
| 4.1-C13 | RTOS | UNVERIFIED (no_primary_source_located) | Microsoft Learn ThreadX chapter 1 calls ThreadX an RTOS 'designed specifically for deeply embedded applications' but does not state the timing property; SP 800-82r3 sa... |
| 4.1-C15 | Site surveys | PARTIALLY VERIFIED | Measurement, interference, AP placement, channels and power matched (SP 800-48r1, legacy 802.11, 2008). Building materials and finding unauthorised APs not matched. |
| 4.1-C16 | Heat maps | PARTIALLY VERIFIED | Mapping coverage from survey measurements and signal extending beyond boundaries matched; the term 'heat map' and its visual form are not in the source. |
| 4.1-C24 | WPA3 | UNVERIFIED (candidate_source_inaccessible) | WPA3 claims (SAE, 192-bit mode) need the Wi-Fi Alliance specification, which is login-gated. |
| 4.1-C30 | Static code analysis | VERIFIED | Matches (no execution, source/binary, SAST, vulnerable patterns, early in development). 'Bytecode' is covered by 'binary/compiled code'. |
| 4.2-C03 | Classification | PARTIALLY VERIFIED | Labels with protection requirements per class matched (IR 8496 is an initial public draft). Example label set and the specific handling dimensions (retention, disposal... |
| 4.3-C08 | Dark web sources | UNVERIFIED (no_primary_source_located) | No primary source located; ATT&CK only cites commercial 'dark web profile' reports. |
| 4.3-C20 | Exposure factor | UNVERIFIED (no_primary_source_located) | No primary source for EF/SLE formula. NISTIR 8286 uses 'exposure factor' in a different sense (see 5.2-C16 disagreement, unchanged). |
| 4.3-C29 | Rescanning | UNVERIFIED (no_primary_source_located) | SP 800-137 'rescanned to reassess risk' refers to new NVD data, not confirming a fix, so it does not verify the definition. |
| 4.4-C02 | Applications | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA monitoring-target category. |
| 4.4-C03 | Infrastructure | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA monitoring-target category. |
| 4.5-C08 | Agent-based filtering | PARTIALLY VERIFIED | Endpoint-enforced filtering that applies on and off network matched for Defender for Endpoint. Vendor documentation describes the vendor's product, not a vendor-neutra... |
| 4.5-C10 | URL scanning | PARTIALLY VERIFIED | URL scanning and time-of-click checking matched for email/Office links. Content analysis and newly created destinations not matched. Vendor documentation describes the... |
| 4.5-C11 | Content categorization | PARTIALLY VERIFIED | Category-based policy matched; the specific categories and the allow/warn options not matched. Vendor documentation describes the vendor's product, not a vendor-neutra... |
| 4.5-C23 | Email gateway | PARTIALLY VERIFIED | Anti-spam, anti-malware and anti-phishing filtering matched. Sandboxing, URL rewriting, encryption and DLP not matched; EOP is a cloud filtering service, not called a ... |
| 4.5-C27 | EDR/XDR | PARTIALLY VERIFIED | Every EDR and XDR claim matched, but only in Microsoft product descriptions. Vendor documentation describes the vendor's product, not a vendor-neutral definition; per ... |
| 4.5-C28 | User behavior analytics | PARTIALLY VERIFIED | Baselines for users and entities, flagging deviations and the threat examples matched (Microsoft Sentinel UEBA). Vendor documentation describes the vendor's product, n... |
| 4.6-C14 | Rule-based | PARTIALLY VERIFIED | AMBIGUITY: RFC 4949/ISO 7498-2 match 'rules imposed for all users' but say the rules 'usually rely on comparison of the sensitivity of the resource ... and ... attribu... |
| 4.6-C33 | Password vaulting | UNVERIFIED (no_primary_source_located) | AWS Secrets Manager rotation docs support rotation only; vaulted check-out and per-use recording not matched by any inspected source. |
| 4.6-C36 | Privileged access management tools | PARTIALLY VERIFIED | Just-in-time elevation and oversight matched. Discovery, vaulting, ephemeral credentials, session recording and approval workflows not matched. Vendor documentation de... |
| 4.7-C05 | Ticket creation | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation benefit label. |
| 4.7-C06 | Escalation | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation benefit label. |
| 4.7-C07 | Enable/disable services and access | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation benefit label. |
| 4.7-C10 | Efficiency/time saving | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation benefit label. |
| 4.7-C12 | Standard infrastructure configurations | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation benefit label. |
| 4.7-C13 | Secure scaling | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation benefit label. |
| 4.7-C14 | Employee retention | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation benefit label. |
| 4.7-C15 | Reaction time | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation benefit label. |
| 4.7-C16 | Workforce multiplier | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation benefit label. |
| 4.7-C17 | Complexity | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation consideration label. |
| 4.7-C18 | Cost | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation consideration label. |
| 4.7-C20 | Technical debt | UNVERIFIED (context_only_no_definition) | SP 800-218 uses 'technical debt' (shift left minimises it) without defining it. |
| 4.7-C21 | Ongoing supportability | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA automation consideration label. |
| 4.8-C13 | Legal hold | PARTIALLY VERIFIED | Duty to preserve ESI when litigation is pending or anticipated matched (FRCP 37(e)); preservation by hold matched (Microsoft). FRCP does not use the term 'legal hold';... |
| 4.8-C18 | E-discovery | VERIFIED | Matches: identify, preserve, collect, review/analyse, produce ESI for litigation, investigations and regulatory requests. |
| 5.1-C17 | Regulatory | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 governance 'external considerations' label. |
| 5.1-C18 | Legal | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 governance 'external considerations' label. |
| 5.1-C19 | Industry | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 governance 'external considerations' label. |
| 5.1-C20 | Local/regional | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 governance 'external considerations' label. |
| 5.1-C21 | National | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 governance 'external considerations' label. |
| 5.1-C22 | Global | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 governance 'external considerations' label. |
| 5.1-C25 | Government entities | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 governance 'external considerations' label. |
| 5.2-C05 | Ad hoc | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 risk-assessment cadence label. |
| 5.2-C06 | Recurring | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 risk-assessment cadence label. |
| 5.2-C07 | One-time | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 risk-assessment cadence label. |
| 5.2-C13 | ARO | UNVERIFIED (no_primary_source_located) | No public primary source located (not in NIST glossary, IR 8286 series, SP 800-30r1). |
| 5.2-C16 | Exposure factor | UNVERIFIED (no_primary_source_located) | First-pass terminology disagreement with NISTIR 8286 retained; no new primary source. |
| 5.2-C21 | Expansionary | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 risk-appetite posture label (NIST IR 8286 series discusses risk appetite but not these postures). |
| 5.2-C22 | Conservative | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 risk-appetite posture label (NIST IR 8286 series discusses risk appetite but not these postures). |
| 5.2-C23 | Neutral | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA SY0-701 risk-appetite posture label (NIST IR 8286 series discusses risk appetite but not these postures). |
| 5.2-C26 | Exemption | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA label; no primary definition distinguishing exemption from exception. |
| 5.3-C03 | Evidence of internal audits | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA vendor-assessment label. |
| 5.3-C11 | MSA | UNVERIFIED (no_primary_source_located) | Contract-law term; no public primary security source defines it. |
| 5.3-C14 | BPA | UNVERIFIED (no_primary_source_located) | Business-agreement term; no public primary source located (SP 800-47r1 covers ISAs/MOUs, not BPAs). |
| 5.4-C01 | Internal reporting | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA compliance-reporting label. |
| 5.4-C06 | Loss of license | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA consequence label. |
| 5.4-C07 | Contractual impacts | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA consequence label. |
| 5.4-C12 | Local/regional law | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA jurisdiction label. |
| 5.4-C13 | National law | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA jurisdiction label. |
| 5.5-C05 | Regulatory | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA assessment-type label. |
| 5.5-C06 | Examinations | UNVERIFIED (no_primary_source_located) | No primary definition of a regulatory 'examination' fetched (regulator handbooks not inspected). |
| 5.5-C12 | Integrated | UNVERIFIED (no_primary_source_located) | No primary definition of purple team located. |
| 5.6-C04 | Risky | UNVERIFIED (comptia_label_no_primary_definition) | CompTIA behaviour label. The shadow-IT example is supported by SP 800-124r2 (see 2.1-C06), but 'risky behavior' is not defined. |

## Limitations

- AI-agent review; no SME/human verification. Agreement with earlier AI reviews is not verification.
- Vendor documentation (Microsoft, AWS, systemd) verifies product behaviour only.
- SP 800-30 (2002) is withdrawn; NIST IR 8496 is an initial public draft; SP 800-48 Rev. 1 covers legacy 802.11.
- Live web pages may change; fetched_sha256 identifies the inspected bytes (raw files are kept in the session scratchpad, not the repo).
- Statutes (18 U.S.C. 1831, 15 U.S.C. 6821, FRCP 37(e)) are US-specific and narrower than the general exam terms.
- PARTIALLY VERIFIED does not mean the unmatched claims are wrong; no definition was CONTRADICTED in pass 2.
