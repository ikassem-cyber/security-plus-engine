# CX-8 Domain 3 definition verification (2026-11-09, W-CX8-D3)

AI-agent source check against fetched, inspected public primary sources; not SME/human verification. Processed **114 of 114** Domain 3 definitions (objectives: 3.1, 3.2, 3.3, 3.4). Full records: `d3-verification.json`. No curriculum or question file was edited.

## Summary

| Status | Processed (114) | Of these, previously lacking an inspected source (68) |
|---|---|---|
| VERIFIED | 62 | 25 |
| PARTIALLY VERIFIED | 35 | 26 |
| CONTRADICTED | 0 | 0 |
| UNVERIFIED | 17 | 17 |

- Quote-match failures: 0.
- Proposed corrections: 0.

## By objective

| Objective | VERIFIED | PARTIALLY | CONTRADICTED | UNVERIFIED |
|---|---|---|---|---|
| 3.1 | 13 | 10 | 0 | 9 |
| 3.2 | 19 | 9 | 0 | 2 |
| 3.3 | 10 | 10 | 0 | 5 |
| 3.4 | 20 | 6 | 0 | 1 |

## Per-definition status

| Concept | Name | Status | Prior (C1) category | Main source(s) | Items mapped |
|---|---|---|---|---|---|
| 3.1-C01 | Cloud | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-145, The NIST Definition of Cloud Co; NIST gl: cloud computing | 9 |
| 3.1-C02 | IaC | VERIFIED | prior_ai_inspected_verified | NIST SP 800-204C, Implementation of DevSecOps fo | 7 |
| 3.1-C03 | Serverless | PARTIALLY VERIFIED | prior_ai_inspected_verified | AWS Lambda Developer Guide: What is AWS Lambda? | 8 |
| 3.1-C04 | Microservices | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-204, Security Strategies for Microse; NIST gl: microservice | 6 |
| 3.1-C05 | On-premises | UNVERIFIED | prior_ai_inspected_partial | none located | 8 |
| 3.1-C06 | Centralized vs. decentralized | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 3.1-C07 | Containerization | VERIFIED | prior_ai_inspected_verified | NIST SP 800-190, Application Container Security ; NIST gl: container | 7 |
| 3.1-C08 | Virtualization | VERIFIED | prior_ai_inspected_verified | NIST SP 800-190, Application Container Security ; NIST gl: hypervisor; NIST gl: virtualization | 9 |
| 3.1-C09 | IoT | VERIFIED | prior_ai_inspected_partial | NIST gl: Internet of Things; NIST gl: IoT device | 6 |
| 3.1-C10 | ICS/SCADA | VERIFIED | prior_ai_inspected_verified | NIST gl: industrial control system; NIST gl: supervisory control and data acquisitio | 8 |
| 3.1-C11 | RTOS | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-82 Rev. 3, Guide to Operational Tech | 7 |
| 3.1-C12 | Embedded systems | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 3.1-C13 | High availability | VERIFIED | prior_ai_inspected_partial | NIST gl: failover; NIST gl: high availability | 6 |
| 3.1-C14 | Responsibility matrix | PARTIALLY VERIFIED | prior_ai_inspected_partial | AWS: Shared Responsibility Model | 8 |
| 3.1-C15 | Hybrid considerations | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: hybrid cloud | 8 |
| 3.1-C16 | Third-party vendors | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-161 Rev. 1 (update 1), Cybersecurity; NIST gl: vendor | 6 |
| 3.1-C17 | Physical isolation | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: air gap | 6 |
| 3.1-C18 | Air-gapped | VERIFIED | prior_ai_inspected_verified | NIST gl: air gap | 8 |
| 3.1-C19 | Logical segmentation | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: VLAN | 7 |
| 3.1-C20 | SDN | VERIFIED | prior_ai_inspected_partial | RFC 7426, Software-Defined Networking (SDN): Lay | 8 |
| 3.1-C21 | Availability | VERIFIED | prior_ai_inspected_verified | NIST gl: availability | 6 |
| 3.1-C22 | Resilience | VERIFIED | prior_ai_inspected_verified | NIST gl: resilience | 7 |
| 3.1-C23 | Cost | UNVERIFIED | prior_checked_no_primary_found | none located | 8 |
| 3.1-C24 | Responsiveness | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 3.1-C25 | Scalability | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-145, The NIST Definition of Cloud Co; NIST gl: scalability | 7 |
| 3.1-C26 | Ease of deployment | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 3.1-C27 | Risk transference | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-39, Managing Information Security Ri; NIST gl: risk response | 6 |
| 3.1-C28 | Ease of recovery | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 3.1-C29 | Patch availability | VERIFIED | prior_checked_no_primary_found | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch | 7 |
| 3.1-C30 | Inability to patch | VERIFIED | prior_checked_no_primary_found | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch; NIST SP 800-82 Rev. 3, Guide to Operational Tech | 8 |
| 3.1-C31 | Power | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 3.1-C32 | Compute | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 3.2-C01 | Device placement | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-41 Rev. 1, Guidelines on Firewalls a; NIST SP 800-94, Guide to Intrusion Detection and | 9 |
| 3.2-C02 | Security zones | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: demilitarized zone; NIST gl: security domain | 8 |
| 3.2-C03 | Attack surface | VERIFIED | prior_ai_inspected_verified | NIST gl: attack surface | 8 |
| 3.2-C04 | Connectivity | UNVERIFIED | prior_checked_no_primary_found | none located | 10 |
| 3.2-C05 | Failure modes | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: fail safe; NIST gl: fail secure | 8 |
| 3.2-C06 | Device attributes | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-94, Guide to Intrusion Detection and | 9 |
| 3.2-C07 | Fail-open | PARTIALLY VERIFIED | prior_ai_inspected_partial | CWE-636: Not Failing Securely ('Failing Open') | 9 |
| 3.2-C08 | Fail-closed | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: fail secure | 8 |
| 3.2-C09 | Active vs. passive | VERIFIED | prior_ai_inspected_partial | NIST SP 800-94, Guide to Intrusion Detection and | 8 |
| 3.2-C10 | Inline vs. tap/monitor | VERIFIED | prior_ai_inspected_partial | NIST SP 800-94, Guide to Intrusion Detection and | 8 |
| 3.2-C11 | Jump server | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: bastion host | 7 |
| 3.2-C12 | Proxy server | VERIFIED | prior_ai_inspected_partial | NIST SP 800-41 Rev. 1, Guidelines on Firewalls a; NIST gl: proxy; NIST gl: proxy server | 7 |
| 3.2-C13 | IPS/IDS | VERIFIED | prior_ai_inspected_partial | NIST SP 800-94, Guide to Intrusion Detection and; NIST gl: intrusion detection system; NIST gl: intrusion prevention system | 8 |
| 3.2-C14 | Load balancer | PARTIALLY VERIFIED | prior_ai_inspected_verified | What is Azure Load Balancer? | 8 |
| 3.2-C15 | Sensors | VERIFIED | prior_ai_inspected_verified | NIST gl: sensor | 7 |
| 3.2-C16 | 802.1X | VERIFIED | prior_ai_inspected_verified | NIST SP 800-97, Establishing Wireless Robust Sec; RFC 3580, IEEE 802.1X Remote Authentication Dial | 9 |
| 3.2-C17 | EAP | VERIFIED | prior_ai_inspected_verified | NIST SP 800-97, Establishing Wireless Robust Sec; NIST gl: Extensible Authentication Protocol; RFC 3748, Extensible Authentication Protocol (EA | 9 |
| 3.2-C18 | WAF | VERIFIED | prior_ai_inspected_verified | NIST SP 800-215, Guide to a Secure Enterprise Ne; NIST SP 800-41 Rev. 1, Guidelines on Firewalls a; NIST gl: application firewall | 8 |
| 3.2-C19 | UTM | VERIFIED | prior_ai_inspected_partial | NIST SP 800-215, Guide to a Secure Enterprise Ne; NIST SP 800-41 Rev. 1, Guidelines on Firewalls a | 6 |
| 3.2-C20 | NGFW | VERIFIED | prior_ai_inspected_verified | NIST SP 800-215, Guide to a Secure Enterprise Ne | 8 |
| 3.2-C21 | Layer 4/Layer 7 | VERIFIED | prior_ai_inspected_verified | NIST SP 800-41 Rev. 1, Guidelines on Firewalls a | 8 |
| 3.2-C22 | VPN | VERIFIED | prior_ai_inspected_verified | NIST SP 800-46 Rev. 2, Guide to Enterprise Telew; NIST gl: virtual private network | 9 |
| 3.2-C23 | Remote access | VERIFIED | prior_ai_inspected_partial | NIST SP 800-46 Rev. 2, Guide to Enterprise Telew; NIST gl: remote access | 9 |
| 3.2-C24 | Tunneling | VERIFIED | prior_ai_inspected_verified | NIST gl: tunneling | 8 |
| 3.2-C25 | TLS | VERIFIED | prior_ai_inspected_verified | NIST gl: Transport Layer Security; RFC 8446, The Transport Layer Security (TLS) Pro | 8 |
| 3.2-C26 | IPsec | VERIFIED | prior_ai_inspected_verified | NIST SP 800-41 Rev. 1, Guidelines on Firewalls a; RFC 4301, Security Architecture for the Internet | 10 |
| 3.2-C27 | SD-WAN | VERIFIED | prior_ai_inspected_partial | NIST SP 800-215, Guide to a Secure Enterprise Ne | 7 |
| 3.2-C28 | SASE | VERIFIED | prior_ai_inspected_partial | NIST SP 800-215, Guide to a Secure Enterprise Ne | 9 |
| 3.2-C29 | Selection of effective controls | UNVERIFIED | prior_checked_no_primary_found | none located | 8 |
| 3.2-C30 | Port security | PARTIALLY VERIFIED | prior_ai_inspected_verified | Junos OS: Overview of Port Security | 9 |
| 3.3-C01 | Regulated | UNVERIFIED | prior_checked_no_primary_found | none located | 8 |
| 3.3-C02 | Trade secret | VERIFIED | prior_ai_inspected_verified | USPTO: Trade secret policy; WIPO: Trade Secrets | 7 |
| 3.3-C03 | Intellectual property | VERIFIED | prior_ai_inspected_verified | NIST gl: intellectual property | 7 |
| 3.3-C04 | Legal information | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 3.3-C05 | Financial information | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 3.3-C06 | Human- and non-human-readable | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST gl: machine-readable | 6 |
| 3.3-C07 | Sensitive | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: sensitive information; NIST gl: sensitivity | 6 |
| 3.3-C08 | Confidential | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: confidentiality | 7 |
| 3.3-C09 | Public | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: public information | 7 |
| 3.3-C10 | Restricted | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 3.3-C11 | Private | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST gl: personally identifiable information | 7 |
| 3.3-C12 | Critical | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST gl: critical | 7 |
| 3.3-C13 | Data at rest | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 3.3-C14 | Data in transit | VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: Transport Layer Security | 7 |
| 3.3-C15 | Data in use | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 8 |
| 3.3-C16 | Data sovereignty | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-144, Guidelines on Security and Priv | 8 |
| 3.3-C17 | Geolocation | VERIFIED | prior_checked_no_primary_found | NIST SP 800-144, Guidelines on Security and Priv; NIST gl: geolocation | 7 |
| 3.3-C18 | Geographic restrictions | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-144, Guidelines on Security and Priv; Regulation (EU) 2016/679 (General Data Protectio | 8 |
| 3.3-C19 | Encryption | VERIFIED | prior_ai_inspected_verified | NIST gl: encryption | 8 |
| 3.3-C20 | Hashing | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: hash function | 7 |
| 3.3-C21 | Masking | VERIFIED | prior_ai_inspected_verified | Dynamic data masking - SQL Server; NIST gl: masking | 8 |
| 3.3-C22 | Tokenization | VERIFIED | prior_ai_inspected_partial | Information Supplement: PCI DSS Tokenization Gui | 8 |
| 3.3-C23 | Obfuscation | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 3.3-C24 | Segmentation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 3.3-C25 | Permission restrictions | VERIFIED | prior_ai_inspected_verified | NIST gl: access control; NIST gl: least privilege | 7 |
| 3.4-C01 | Load balancing vs. clustering | PARTIALLY VERIFIED | prior_ai_inspected_verified | Failover Clustering in Windows Server and Azure ; What is Azure Load Balancer? | 8 |
| 3.4-C02 | Geographic dispersion | VERIFIED | prior_ai_inspected_partial | NIST SP 800-34 Rev. 1, Contingency Planning Guid; NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 3.4-C03 | Platform diversity | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 3.4-C04 | Multi-cloud systems | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-215, Guide to a Secure Enterprise Ne | 7 |
| 3.4-C05 | Continuity of operations | VERIFIED | prior_ai_inspected_verified | NIST gl: continuity of operations plan | 7 |
| 3.4-C06 | Hot site | VERIFIED | prior_ai_inspected_partial | NIST SP 800-34 Rev. 1, Contingency Planning Guid; NIST gl: hot site | 8 |
| 3.4-C07 | Cold site | VERIFIED | prior_ai_inspected_verified | NIST SP 800-34 Rev. 1, Contingency Planning Guid; NIST gl: cold site | 8 |
| 3.4-C08 | Warm site | VERIFIED | prior_ai_inspected_partial | NIST SP 800-34 Rev. 1, Contingency Planning Guid; NIST gl: warm site | 8 |
| 3.4-C09 | People | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 3.4-C10 | Technology | VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: capacity planning | 6 |
| 3.4-C11 | Infrastructure | VERIFIED | prior_ai_inspected_partial | NIST SP 800-34 Rev. 1, Contingency Planning Guid; NIST SP 800-53 Rev. 5, Security and Privacy Cont | 6 |
| 3.4-C12 | Tabletop exercises | VERIFIED | prior_ai_inspected_verified | NIST gl: tabletop exercise | 7 |
| 3.4-C13 | Failover testing | VERIFIED | prior_ai_inspected_partial | NIST SP 800-34 Rev. 1, Contingency Planning Guid; NIST gl: failover | 6 |
| 3.4-C14 | Simulation | VERIFIED | prior_ai_inspected_partial | NIST gl: exercise; NIST gl: functional exercise | 6 |
| 3.4-C15 | Parallel processing | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-34 Rev. 1, Contingency Planning Guid | 8 |
| 3.4-C16 | Onsite/offsite | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-34 Rev. 1, Contingency Planning Guid | 8 |
| 3.4-C17 | Frequency | VERIFIED | prior_ai_inspected_verified | NIST SP 800-34 Rev. 1, Contingency Planning Guid | 8 |
| 3.4-C18 | Encryption | VERIFIED | prior_ai_inspected_verified | NIST SP 800-34 Rev. 1, Contingency Planning Guid | 6 |
| 3.4-C19 | Snapshots | VERIFIED | prior_ai_inspected_verified | NIST SP 800-209, Security Guidelines for Storage; NIST gl: snapshot | 7 |
| 3.4-C20 | Recovery | VERIFIED | prior_ai_inspected_partial | NIST gl: backup; NIST gl: recovery | 7 |
| 3.4-C21 | Replication | VERIFIED | prior_ai_inspected_partial | NIST SP 800-209, Security Guidelines for Storage | 9 |
| 3.4-C22 | Journaling | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-209, Security Guidelines for Storage | 7 |
| 3.4-C23 | Generators | VERIFIED | prior_ai_inspected_verified | NIST SP 800-34 Rev. 1, Contingency Planning Guid | 6 |
| 3.4-C24 | UPS | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: uninterruptible power supply | 8 |
| 3.4-C25 | High availability | VERIFIED | prior_ai_inspected_verified | NIST gl: failover; NIST gl: high availability | 6 |
| 3.4-C26 | Capacity planning | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: capacity planning | 9 |
| 3.4-C27 | Backups | VERIFIED | prior_ai_inspected_verified | NIST gl: backup | 9 |

## Differences from earlier AI records (docs/phase3/c1)

- 3.1-C01: prior verified (verification-b5.json) -> now PARTIALLY VERIFIED
- 3.1-C03: prior verified (verification-b5.json) -> now PARTIALLY VERIFIED
- 3.1-C04: prior verified (verification-b2.json) -> now PARTIALLY VERIFIED
- 3.1-C05: prior partially_verified (verification-b5.json) -> now UNVERIFIED
- 3.1-C09: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.1-C11: prior verified (verification-b5.json) -> now PARTIALLY VERIFIED
- 3.1-C13: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.1-C17: prior verified (verification-b3.json) -> now PARTIALLY VERIFIED
- 3.1-C20: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.1-C29: prior unverifiable (verification-b6.json) -> now VERIFIED
- 3.1-C30: prior unverifiable (verification-b2.json) -> now VERIFIED
- 3.2-C09: prior partially_verified (verification.json) -> now VERIFIED
- 3.2-C10: prior partially_verified (verification.json) -> now VERIFIED
- 3.2-C12: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.2-C13: prior partially_verified (verification.json) -> now VERIFIED
- 3.2-C14: prior verified (verification-b3.json) -> now PARTIALLY VERIFIED
- 3.2-C19: prior partially_verified (verification-b4.json) -> now VERIFIED
- 3.2-C23: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.2-C27: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.2-C28: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.2-C30: prior verified (verification-b2.json) -> now PARTIALLY VERIFIED
- 3.3-C06: prior unverifiable (verification-b3.json) -> now PARTIALLY VERIFIED
- 3.3-C11: prior unverifiable (verification-b4.json) -> now PARTIALLY VERIFIED
- 3.3-C12: prior unverifiable (verification-b4.json) -> now PARTIALLY VERIFIED
- 3.3-C14: prior partially_verified (verification-b2.json) -> now VERIFIED
- 3.3-C16: prior unverifiable (verification-b3.json) -> now PARTIALLY VERIFIED
- 3.3-C17: prior unverifiable (verification-b3.json) -> now VERIFIED
- 3.3-C22: prior partially_verified (verification.json) -> now VERIFIED
- 3.4-C01: prior verified (verification-b4.json) -> now PARTIALLY VERIFIED
- 3.4-C02: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.4-C06: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.4-C08: prior partially_verified (verification-b5.json) -> now VERIFIED
- 3.4-C10: prior partially_verified (verification-b4.json) -> now VERIFIED
- 3.4-C11: prior partially_verified (verification-b4.json) -> now VERIFIED
- 3.4-C13: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.4-C14: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.4-C20: prior partially_verified (verification-b6.json) -> now VERIFIED
- 3.4-C21: prior partially_verified (verification-b2.json) -> now VERIFIED
- 3.4-C26: prior verified (verification-b5.json) -> now PARTIALLY VERIFIED

## Contradictions and proposed corrections (not applied; route through the existing pipeline)


## Source disagreements and ambiguities documented (no correction proposed; adjudicate via the source-conflict reconciliation standard where flagged)

- **3.1-C01 Cloud** (PARTIALLY VERIFIED): On-demand delivery of servers/storage/applications from a provider verified. 'Over the internet' is narrower than NIST ('network access'); private clouds may be organization-operated and on premises. The lesson describes the common public-cloud case; not a contradiction, no correction proposed.
- **3.1-C27 Risk transference** (PARTIALLY VERIFIED): Shifting risk to another party (insurer) verified. Terminology differs: NIST SP 800-39 'transfer' = entire responsibility, 'sharing' = a portion; the lesson's 'some risk' matches NIST 'sharing'. CompTIA SY0-701 lists only 'transfer'; for SY0-701 the lesson's reading (shifting risk, e.g. to an insurer or provider) is defensible. Not a contradiction; no correction proposed.
- **3.3-C06 Human- and non-human-readable** (PARTIALLY VERIFIED): Machine-oriented data verified; 'human-readable' and the binary/encoded examples not matched. Note the U.S.-law sense of 'machine-readable' (structured data such as CSV) is not the same as 'non-human-readable'.
- **3.3-C16 Data sovereignty** (PARTIALLY VERIFIED): Laws of the storage/processing jurisdiction applying to data verified. Sources differ in emphasis: SP 800-144 notes the laws where data was collected may continue to apply after transfer (e.g., GDPR Chapter V), so 'the country where it is stored or processed' is not the only jurisdiction. Acceptable for SY0-701; no correction proposed.
- **3.4-C15 Parallel processing** (PARTIALLY VERIFIED): SOURCE AMBIGUITY (for adjudication, not a correction): NIST SP 800-34r1 lists a 'parallel' test among contingency-plan test methods but does not define it, and no inspected source defines 'parallel processing' as a test. The lesson's reading (run the recovery system alongside production and compare, without disrupting it) is the conventional 'parallel test'. In general computing, 'parallel processing' means simultaneous processing across multiple processors/systems, and some Security+ study materials explain the SY0-701 term in that capacity/resilience sense; those materials were not inspected (not primary sources). Decide which reading fits SY0-701 3.4 'Testing' through the source-conflict reconciliation standard. Affected: If the adjudicator adopts a different reading, review all items mapped to 3.4-C15 (Q2166, Q2167, Q2206, Q2477, Q2780, Q4407, Q4408, Q5424; PBQ-0029) and the lesson explanation/misconceptions/exam cue. No change proposed by this verifier.
- **3.4-C19 Snapshots** (VERIFIED): Point-in-time copies for quick restoration verified. SP 800-209 also notes that if the source data is unavailable the snapshots will not be usable (snapshots are not independent backups) - the lesson does not claim otherwise.

## UNVERIFIED

3.1-C05 (On-premises), 3.1-C06 (Centralized vs. decentralized), 3.1-C12 (Embedded systems), 3.1-C23 (Cost), 3.1-C24 (Responsiveness), 3.1-C26 (Ease of deployment), 3.1-C28 (Ease of recovery), 3.1-C31 (Power), 3.1-C32 (Compute), 3.2-C04 (Connectivity), 3.2-C29 (Selection of effective controls), 3.3-C01 (Regulated), 3.3-C04 (Legal information), 3.3-C05 (Financial information), 3.3-C10 (Restricted), 3.3-C23 (Obfuscation), 3.4-C09 (People)

## Method and limits

Public primary sources fetched with curl (raw HTML/text/PDF bytes) into a session scratchpad; PDFs text-extracted with the repo's stdlib tools/pdf_text.py; each recorded quote is checked programmatically as a substring of the fetched text after whitespace/quote normalisation (PDF extraction splits words). Status is VERIFIED only when every substantive factual claim of the definition matched an inspected quote (illustrative examples excepted); PARTIALLY VERIFIED when the core matched but at least one claim did not; UNVERIFIED when no usable primary source was inspected; CONTRADICTED when an inspected source states otherwise. Only the term being looked up was sent in requests. No curriculum or question files were edited.

- AI-agent review; no SME/human verification. Agreement with earlier AI reviews is not treated as verification.
- PDF quotes come from a stdlib text extraction; typeset text differs trivially (split words, dropped apostrophes).
- Vendor documentation (Microsoft, Apple) verifies product-specific behavior only.
- Glossary pages and live vendor/OWASP pages may change; fetched_sha256 identifies the inspected bytes (not stored in the repo).
- Impact analysis is limited to items mapped to the concept by concept_id; distractors referencing a concept from other items are not traced.
- The CompTIA objectives PDF is a scope source only and was not used to verify any definition.

## Sources inspected

- NIST CSRC Glossary: cloud computing (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/cloud_computing>
- NIST SP 800-145, The NIST Definition of Cloud Computing (September 2011) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf>
- NIST SP 800-204C, Implementation of DevSecOps for a Microservices-based Application with Service Mesh (March 2022) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204C.pdf>
- AWS Lambda Developer Guide: What is AWS Lambda? (live page, retrieved 2026-11-09) <https://docs.aws.amazon.com/lambda/latest/dg/welcome.html>
- NIST SP 800-204, Security Strategies for Microservices-based Application Systems (August 2019) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204.pdf>
- NIST CSRC Glossary: microservice (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/microservice>
- NIST CSRC Glossary: container (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/container>
- NIST SP 800-190, Application Container Security Guide (September 2017) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-190.pdf>
- NIST CSRC Glossary: virtualization (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/virtualization>
- NIST CSRC Glossary: hypervisor (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/hypervisor>
- NIST CSRC Glossary: Internet of Things (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/internet_of_things>
- NIST CSRC Glossary: IoT device (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/iot_device>
- NIST CSRC Glossary: industrial control system (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/industrial_control_system>
- NIST CSRC Glossary: supervisory control and data acquisition (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/supervisory_control_and_data_acquisition>
- NIST SP 800-82 Rev. 3, Guide to Operational Technology (OT) Security (Rev. 3, September 2023) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-82r3.pdf>
- NIST CSRC Glossary: high availability (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/high_availability>
- NIST CSRC Glossary: failover (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/failover>
- AWS: Shared Responsibility Model (live page, retrieved 2026-11-09) <https://aws.amazon.com/compliance/shared-responsibility-model/>
- NIST CSRC Glossary: hybrid cloud (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/hybrid_cloud>
- NIST CSRC Glossary: vendor (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/vendor>
- NIST SP 800-161 Rev. 1 (update 1), Cybersecurity Supply Chain Risk Management Practices for Systems and Organizations (Rev. 1, May 2022 (update 1, November 2024)) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-161r1-upd1.pdf>
- NIST CSRC Glossary: air gap (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/air_gap>
- NIST SP 800-53 Rev. 5, Security and Privacy Controls for Information Systems and Organizations (Rev. 5, September 2020 (includes updates as of 12-10-2020)) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf>
- NIST CSRC Glossary: VLAN (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/vlan>
- RFC 7426, Software-Defined Networking (SDN): Layers and Architecture Terminology (January 2015 (Informational, SDNRG)) <https://www.rfc-editor.org/rfc/rfc7426.txt>
- NIST CSRC Glossary: availability (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/availability>
- NIST CSRC Glossary: resilience (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/resilience>
- NIST CSRC Glossary: scalability (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/scalability>
- NIST SP 800-39, Managing Information Security Risk: Organization, Mission, and Information System View (March 2011) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-39.pdf>
- NIST CSRC Glossary: risk response (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/risk_response>
- NIST SP 800-40 Rev. 4, Guide to Enterprise Patch Management Planning: Preventive Maintenance for Technology (Rev. 4, April 2022) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-40r4.pdf>
- NIST SP 800-94, Guide to Intrusion Detection and Prevention Systems (IDPS) (February 2007) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-94.pdf>
- NIST SP 800-41 Rev. 1, Guidelines on Firewalls and Firewall Policy (Rev. 1, September 2009) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-41r1.pdf>
- NIST CSRC Glossary: demilitarized zone (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/demilitarized_zone>
- NIST CSRC Glossary: security domain (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/security_domain>
- NIST CSRC Glossary: attack surface (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/attack_surface>
- NIST CSRC Glossary: fail safe (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/fail_safe>
- NIST CSRC Glossary: fail secure (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/fail_secure>
- CWE-636: Not Failing Securely ('Failing Open') (CWE 5.0 page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/636.html>
- NIST CSRC Glossary: bastion host (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/bastion_host>
- NIST CSRC Glossary: proxy server (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/proxy_server>
- NIST CSRC Glossary: proxy (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/proxy>
- NIST CSRC Glossary: intrusion prevention system (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/intrusion_prevention_system>
- NIST CSRC Glossary: intrusion detection system (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/intrusion_detection_system>
- What is Azure Load Balancer? (live page, retrieved 2026-11-09) <https://learn.microsoft.com/en-us/azure/load-balancer/load-balancer-overview>
- NIST CSRC Glossary: sensor (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/sensor>
- RFC 3580, IEEE 802.1X Remote Authentication Dial In User Service (RADIUS) Usage Guidelines (September 2003 (Informational)) <https://www.rfc-editor.org/rfc/rfc3580.txt>
- NIST SP 800-97, Establishing Wireless Robust Security Networks: A Guide to IEEE 802.11i (February 2007) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-97.pdf>
- NIST CSRC Glossary: Extensible Authentication Protocol (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/extensible_authentication_protocol>
- RFC 3748, Extensible Authentication Protocol (EAP) (June 2004 (Proposed Standard)) <https://www.rfc-editor.org/rfc/rfc3748.txt>
- NIST CSRC Glossary: application firewall (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/application_firewall>
- NIST SP 800-215, Guide to a Secure Enterprise Network Landscape (November 2022) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-215.pdf>
- NIST CSRC Glossary: virtual private network (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/virtual_private_network>
- NIST SP 800-46 Rev. 2, Guide to Enterprise Telework, Remote Access, and Bring Your Own Device (BYOD) Security (Rev. 2, July 2016) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-46r2.pdf>
- NIST CSRC Glossary: remote access (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/remote_access>
- NIST CSRC Glossary: tunneling (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/tunneling>
- NIST CSRC Glossary: Transport Layer Security (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/transport_layer_security>
- RFC 8446, The Transport Layer Security (TLS) Protocol Version 1.3 (August 2018 (Proposed Standard)) <https://www.rfc-editor.org/rfc/rfc8446.txt>
- RFC 4301, Security Architecture for the Internet Protocol (December 2005 (Proposed Standard)) <https://www.rfc-editor.org/rfc/rfc4301.txt>
- Junos OS: Overview of Port Security (live page, retrieved 2026-11-09) <https://www.juniper.net/documentation/us/en/software/junos/security-services/topics/topic-map/overview-port-security.html>
- WIPO: Trade Secrets (live page, retrieved 2026-11-09) <https://www.wipo.int/tradesecrets/en/>
- USPTO: Trade secret policy (live page, retrieved 2026-11-09) <https://www.uspto.gov/ip-policy/trade-secret-policy>
- NIST CSRC Glossary: intellectual property (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/intellectual_property>
- NIST CSRC Glossary: machine-readable (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/machine_readable>
- NIST CSRC Glossary: sensitive information (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/sensitive_information>
- NIST CSRC Glossary: sensitivity (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/sensitivity>
- NIST CSRC Glossary: confidentiality (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/confidentiality>
- NIST CSRC Glossary: public information (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/public_information>
- NIST CSRC Glossary: personally identifiable information (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/personally_identifiable_information>
- NIST CSRC Glossary: critical (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/critical>
- NIST SP 800-144, Guidelines on Security and Privacy in Public Cloud Computing (December 2011) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-144.pdf>
- NIST CSRC Glossary: geolocation (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/geolocation>
- Regulation (EU) 2016/679 (General Data Protection Regulation) (OJ L 119, 4.5.2016 (EUR-Lex HTML), retrieved 2026-11-09) <https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679>
- NIST CSRC Glossary: encryption (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/encryption>
- NIST CSRC Glossary: hash function (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/hash_function>
- NIST CSRC Glossary: masking (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/masking>
- Dynamic data masking - SQL Server (live page, retrieved 2026-11-09) <https://learn.microsoft.com/en-us/sql/relational-databases/security/dynamic-data-masking?view=sql-server-ver16>
- Information Supplement: PCI DSS Tokenization Guidelines (Version 2.0, August 2011) <https://www.pcisecuritystandards.org/documents/Tokenization_Guidelines_Info_Supplement.pdf>
- NIST CSRC Glossary: least privilege (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/least_privilege>
- NIST CSRC Glossary: access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/access_control>
- Failover Clustering in Windows Server and Azure Local (live page, retrieved 2026-11-09) <https://learn.microsoft.com/en-us/windows-server/failover-clustering/failover-clustering-overview>
- NIST SP 800-34 Rev. 1, Contingency Planning Guide for Federal Information Systems (Rev. 1, May 2010 (includes updates as of 11-11-2010)) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-34r1.pdf>
- NIST CSRC Glossary: continuity of operations plan (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/continuity_of_operations_plan>
- NIST CSRC Glossary: hot site (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/hot_site>
- NIST CSRC Glossary: cold site (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/cold_site>
- NIST CSRC Glossary: warm site (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/warm_site>
- NIST CSRC Glossary: capacity planning (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/capacity_planning>
- NIST CSRC Glossary: tabletop exercise (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/tabletop_exercise>
- NIST CSRC Glossary: exercise (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/exercise>
- NIST CSRC Glossary: functional exercise (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/functional_exercise>
- NIST CSRC Glossary: snapshot (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/snapshot>
- NIST SP 800-209, Security Guidelines for Storage Infrastructure (October 2020) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-209.pdf>
- NIST CSRC Glossary: recovery (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/recovery>
- NIST CSRC Glossary: backup (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/backup>
- NIST CSRC Glossary: uninterruptible power supply (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/uninterruptible_power_supply>
