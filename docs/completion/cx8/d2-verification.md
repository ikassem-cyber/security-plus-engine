# CX-8 Domain 2 definition verification (2026-11-09, W-CX8)

AI-agent source check against fetched, inspected public primary sources; not SME/human verification. Processed **132 of 132** Domain 2 definitions (objectives: 2.1, 2.2, 2.3, 2.4, 2.5). Full records: `d2-verification.json`. No curriculum or question file was edited.

## Summary

| Status | Processed (132) | Of these, previously lacking an inspected source (92) |
|---|---|---|
| VERIFIED | 75 | 42 |
| PARTIALLY VERIFIED | 33 | 26 |
| CONTRADICTED | 0 | 0 |
| UNVERIFIED | 24 | 24 |

- Quote-match failures: 0.
- Proposed corrections: 0.

## By objective

| Objective | VERIFIED | PARTIALLY | CONTRADICTED | UNVERIFIED |
|---|---|---|---|---|
| 2.1 | 4 | 4 | 0 | 11 |
| 2.2 | 18 | 10 | 0 | 2 |
| 2.3 | 18 | 3 | 0 | 2 |
| 2.4 | 23 | 9 | 0 | 8 |
| 2.5 | 12 | 7 | 0 | 1 |

## Per-definition status

| Concept | Name | Status | Prior (C1) category | Main source(s) | Items mapped |
|---|---|---|---|---|---|
| 2.1-C01 | Nation-state | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-30 Rev. 1, Guide for Conducting Risk; NIST gl: advanced persistent threat | 7 |
| 2.1-C02 | Unskilled attacker | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 2.1-C03 | Hacktivist | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 2.1-C04 | Insider threat | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: insider; NIST gl: insider threat | 7 |
| 2.1-C05 | Organized crime | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 2.1-C06 | Shadow IT | UNVERIFIED | prior_ai_inspected_partial | none located | 8 |
| 2.1-C07 | Internal/external | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-30 Rev. 1, Guide for Conducting Risk | 7 |
| 2.1-C08 | Resources/funding | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-30 Rev. 1, Guide for Conducting Risk | 7 |
| 2.1-C09 | Level of sophistication/capability | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-30 Rev. 1, Guide for Conducting Risk | 7 |
| 2.1-C10 | Data exfiltration | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: exfiltration | 7 |
| 2.1-C11 | Espionage | UNVERIFIED | prior_ai_inspected_partial | none located | 7 |
| 2.1-C12 | Service disruption | VERIFIED | prior_ai_inspected_verified | NIST gl: denial of service | 6 |
| 2.1-C13 | Blackmail | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 2.1-C14 | Financial gain | VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1496: Resource Hijacking; MITRE ATT&CK T1657: Financial Theft | 8 |
| 2.1-C15 | Philosophical/political beliefs | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 2.1-C16 | Ethical | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 2.1-C17 | Revenge | UNVERIFIED | prior_checked_no_primary_found | none located | 8 |
| 2.1-C18 | Disruption/chaos | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 2.1-C19 | War | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 2.2-C01 | Email | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1566: Phishing | 6 |
| 2.2-C02 | SMS | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1660: Phishing (Mobile) | 5 |
| 2.2-C03 | Instant messaging | VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1534: Internal Spearphishing; MITRE ATT&CK T1566.003: Phishing: Spearphishing  | 7 |
| 2.2-C04 | Image-based | PARTIALLY VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1660: Phishing (Mobile) | 7 |
| 2.2-C05 | File-based | PARTIALLY VERIFIED | prior_checked_no_primary_found | MITRE ATT&CK T1566: Phishing | 7 |
| 2.2-C06 | Voice call | VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1566.004: Phishing: Spearphishing  | 7 |
| 2.2-C07 | Removable device | VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1091: Replication Through Removabl; MITRE ATT&CK T1200: Hardware Additions; NIST gl: removable media | 8 |
| 2.2-C08 | Vulnerable software | VERIFIED | prior_ai_inspected_verified | NIST gl: attack surface | 7 |
| 2.2-C09 | Client-based vs. agentless | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-92, Guide to Computer Security Log M | 8 |
| 2.2-C10 | Unsupported systems and applications | VERIFIED | prior_ai_inspected_verified | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch | 6 |
| 2.2-C11 | Wireless | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-153, Guidelines for Securing Wireles | 8 |
| 2.2-C12 | Wired | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 2.2-C13 | Bluetooth | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST gl: Bluetooth | 8 |
| 2.2-C14 | Open service ports | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: attack surface | 7 |
| 2.2-C15 | Default credentials | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1078.001: Valid Accounts: Default  | 7 |
| 2.2-C16 | Managed service providers | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1199: Trusted Relationship | 6 |
| 2.2-C17 | Vendors | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1195: Supply Chain Compromise; NIST gl: vendor | 7 |
| 2.2-C18 | Suppliers | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: supplier | 7 |
| 2.2-C19 | Phishing | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: phishing | 6 |
| 2.2-C20 | Vishing | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1660: Phishing (Mobile) | 8 |
| 2.2-C21 | Smishing | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1660: Phishing (Mobile) | 6 |
| 2.2-C22 | Misinformation/disinformation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: disinformation | 6 |
| 2.2-C23 | Impersonation | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1684.001: Impersonation | 6 |
| 2.2-C24 | Business email compromise | VERIFIED | prior_ai_inspected_partial | IC3 Public Service Announcement I-091124-PSA: Bu | 7 |
| 2.2-C25 | Pretexting | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 2.2-C26 | Watering hole | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: watering hole | 7 |
| 2.2-C27 | Brand impersonation | PARTIALLY VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1684.001: Impersonation | 7 |
| 2.2-C28 | Typosquatting | PARTIALLY VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1583.001: Acquire Infrastructure:  | 7 |
| 2.2-C29 | Supply chain | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: supply chain; NIST gl: supply chain attack | 7 |
| 2.2-C30 | Human vectors/social engineering | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: social engineering | 5 |
| 2.3-C01 | Memory injection | PARTIALLY VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1055: Process Injection | 6 |
| 2.3-C02 | Buffer overflow | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: buffer overflow | 9 |
| 2.3-C03 | Race conditions | VERIFIED | prior_ai_inspected_verified | CWE-362: Concurrent Execution using Shared Resou | 7 |
| 2.3-C04 | Time-of-check | VERIFIED | prior_ai_inspected_verified | CWE-367: Time-of-check Time-of-use (TOCTOU) Race | 7 |
| 2.3-C05 | Time-of-use | VERIFIED | prior_ai_inspected_verified | CWE-367: Time-of-check Time-of-use (TOCTOU) Race | 8 |
| 2.3-C06 | Malicious update | VERIFIED | prior_ai_inspected_partial | CWE-494: Download of Code Without Integrity Chec; MITRE ATT&CK T1195: Supply Chain Compromise | 7 |
| 2.3-C07 | OS-based | PARTIALLY VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1068: Exploitation for Privilege E | 8 |
| 2.3-C08 | Cloud-specific | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 2.3-C09 | SQL injection | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: SQL injection | 8 |
| 2.3-C10 | Cross-site scripting | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: cross site scripting | 10 |
| 2.3-C11 | Firmware | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: firmware | 7 |
| 2.3-C12 | End-of-life | VERIFIED | prior_ai_inspected_verified | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch | 6 |
| 2.3-C13 | Legacy | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 2.3-C14 | VM escape | VERIFIED | prior_ai_inspected_verified | NIST SP 800-125, Guide to Security for Full Virt | 7 |
| 2.3-C15 | Resource reuse | VERIFIED | prior_ai_inspected_verified | CWE-226: Sensitive Information in Resource Not R; NIST gl: object reuse | 7 |
| 2.3-C16 | Service provider | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1199: Trusted Relationship | 7 |
| 2.3-C17 | Hardware provider | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1195.003: Supply Chain Compromise: | 6 |
| 2.3-C18 | Software provider | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1195.002: Supply Chain Compromise: | 6 |
| 2.3-C19 | Cryptographic | PARTIALLY VERIFIED | prior_checked_no_primary_found | CWE-327: Use of a Broken or Risky Cryptographic  | 9 |
| 2.3-C20 | Misconfiguration | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: misconfiguration | 8 |
| 2.3-C21 | Zero-day | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch; NIST gl: zero day attack | 8 |
| 2.3-C22 | Side loading | VERIFIED | prior_ai_inspected_partial | NIST SP 800-124 Rev. 2, Guidelines for Managing  | 8 |
| 2.3-C23 | Jailbreaking | VERIFIED | prior_ai_inspected_partial | NIST SP 800-124 Rev. 2, Guidelines for Managing ; NIST SP 800-163 Rev. 1, Vetting the Security of  | 6 |
| 2.4-C01 | Ransomware | PARTIALLY VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1486: Data Encrypted for Impact | 8 |
| 2.4-C02 | Trojan | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: trojan horse | 7 |
| 2.4-C03 | Worm | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: worm | 8 |
| 2.4-C04 | Spyware | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: spyware | 6 |
| 2.4-C05 | Bloatware | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 2.4-C06 | Virus | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: virus | 6 |
| 2.4-C07 | Keylogger | PARTIALLY VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1056.001: Input Capture: Keyloggin | 7 |
| 2.4-C08 | Logic bomb | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: logic bomb | 8 |
| 2.4-C09 | Rootkit | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: rootkit | 7 |
| 2.4-C10 | Physical brute force | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 2.4-C11 | RFID cloning | UNVERIFIED | prior_checked_no_primary_found | none located | 8 |
| 2.4-C12 | Environmental | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 2.4-C13 | DDoS | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: denial of service; NIST gl: distributed denial of service | 9 |
| 2.4-C14 | Amplified DDoS | VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1498.002: Network Denial of Servic | 8 |
| 2.4-C15 | Reflected DDoS | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1498.002: Network Denial of Servic | 9 |
| 2.4-C16 | DNS attacks | PARTIALLY VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1071.004: Application Layer Protoc; NIST SP 800-81 Rev. 3, Secure Domain Name System | 8 |
| 2.4-C17 | Wireless attacks | PARTIALLY VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1557.004: Adversary-in-the-Middle:; NIST SP 800-153, Guidelines for Securing Wireles | 9 |
| 2.4-C18 | On-path | VERIFIED | cited_at_authoring_no_inspection_record | MITRE ATT&CK T1557: Adversary-in-the-Middle; NIST gl: man-in-the-middle attack | 9 |
| 2.4-C19 | Credential replay | VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1550: Use Alternate Authentication; NIST gl: replay attack | 8 |
| 2.4-C20 | Malicious code | UNVERIFIED | prior_ai_inspected_partial | none located | 8 |
| 2.4-C21 | Injection | VERIFIED | prior_ai_inspected_partial | CWE-74: Improper Neutralization of Special Eleme | 8 |
| 2.4-C22 | Buffer overflow | VERIFIED | prior_ai_inspected_verified | NIST gl: buffer overflow | 9 |
| 2.4-C23 | Application replay | VERIFIED | prior_ai_inspected_partial | CWE-294: Authentication Bypass by Capture-replay; NIST gl: replay attack; RFC 4949, Internet Security Glossary, Version 2 | 8 |
| 2.4-C24 | Privilege escalation | PARTIALLY VERIFIED | prior_ai_inspected_partial | CWE-269: Improper Privilege Management; MITRE ATT&CK T1068: Exploitation for Privilege E | 9 |
| 2.4-C25 | Forgery | VERIFIED | prior_ai_inspected_partial | CWE-352: Cross-Site Request Forgery (CSRF); CWE-918: Server-Side Request Forgery (SSRF); NIST gl: cross site request forgery | 8 |
| 2.4-C26 | Directory traversal | VERIFIED | prior_ai_inspected_verified | CWE-22: Improper Limitation of a Pathname to a R | 8 |
| 2.4-C27 | Downgrade | VERIFIED | prior_ai_inspected_verified | CWE-757: Selection of Less-Secure Algorithm Duri | 8 |
| 2.4-C28 | Collision | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: collision | 6 |
| 2.4-C29 | Birthday | VERIFIED | prior_ai_inspected_partial | RFC 4949, Internet Security Glossary, Version 2 | 6 |
| 2.4-C30 | Password spraying | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1110.003: Brute Force: Password Sp | 7 |
| 2.4-C31 | Password brute force | VERIFIED | cited_at_authoring_no_inspection_record | MITRE ATT&CK T1110: Brute Force; NIST gl: password cracking | 8 |
| 2.4-C32 | Account lockout | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-63B-4, Digital Identity Guidelines:  | 7 |
| 2.4-C33 | Concurrent session usage | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 8 |
| 2.4-C34 | Blocked content | UNVERIFIED | prior_checked_no_primary_found | none located | 8 |
| 2.4-C35 | Impossible travel | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 9 |
| 2.4-C36 | Resource consumption | PARTIALLY VERIFIED | prior_ai_inspected_partial | MITRE ATT&CK T1496: Resource Hijacking | 8 |
| 2.4-C37 | Resource inaccessibility | UNVERIFIED | prior_checked_no_primary_found | none located | 8 |
| 2.4-C38 | Out-of-cycle logging | UNVERIFIED | prior_checked_no_primary_found | none located | 8 |
| 2.4-C39 | Published/documented | VERIFIED | prior_ai_inspected_partial | NIST gl: indicators of compromise | 6 |
| 2.4-C40 | Missing logs | VERIFIED | prior_ai_inspected_verified | MITRE ATT&CK T1070: Indicator Removal | 8 |
| 2.5-C01 | Segmentation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch; NIST SP 800-53 Rev. 5, Security and Privacy Cont | 8 |
| 2.5-C02 | Access control | VERIFIED | prior_ai_inspected_verified | NIST gl: access control | 6 |
| 2.5-C03 | Application allow list | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: application allowlisting | 7 |
| 2.5-C04 | Isolation | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: isolation | 8 |
| 2.5-C05 | Patching | VERIFIED | prior_ai_inspected_verified | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch | 8 |
| 2.5-C06 | Encryption | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST gl: encryption | 8 |
| 2.5-C07 | Monitoring | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 2.5-C08 | Least privilege | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: least privilege | 8 |
| 2.5-C09 | Configuration enforcement | VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 8 |
| 2.5-C10 | Decommissioning | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST SP 800-88 Rev. 2, Guidelines for Media Sani | 10 |
| 2.5-C11 | ACL | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-41 Rev. 1, Guidelines on Firewalls a; NIST gl: access control list | 8 |
| 2.5-C12 | Permissions | VERIFIED | prior_ai_inspected_verified | NIST gl: permission | 8 |
| 2.5-C13 | Hardening encryption | UNVERIFIED | prior_ai_inspected_partial | none located | 7 |
| 2.5-C14 | Endpoint protection | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 2.5-C15 | Host-based firewall | VERIFIED | prior_ai_inspected_verified | NIST gl: host-based firewall | 7 |
| 2.5-C16 | HIPS | VERIFIED | prior_ai_inspected_verified | NIST SP 800-94, Guide to Intrusion Detection and | 8 |
| 2.5-C17 | Disable ports/protocols | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 6 |
| 2.5-C18 | Change default passwords | VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 2.5-C19 | Remove unnecessary software | VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: hardening | 8 |
| 2.5-C20 | Hardening techniques | VERIFIED | prior_ai_inspected_partial | NIST gl: hardening | 7 |

## Differences from earlier AI records (docs/phase3/c1)

- 2.1-C06: prior partially_verified (verification-b2.json) -> now UNVERIFIED
- 2.1-C11: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 2.1-C14: prior partially_verified (verification-b6.json) -> now VERIFIED
- 2.2-C03: prior partially_verified (verification-b4.json) -> now VERIFIED
- 2.2-C05: prior unverifiable (verification-b3.json) -> now PARTIALLY VERIFIED
- 2.2-C06: prior partially_verified (verification-b4.json) -> now VERIFIED
- 2.2-C07: prior partially_verified (verification-b2.json) -> now VERIFIED
- 2.2-C12: prior partially_verified (verification-b4.json) -> now UNVERIFIED
- 2.2-C13: prior verified (verification-b2.json) -> now PARTIALLY VERIFIED
- 2.2-C24: prior partially_verified (verification-b6.json) -> now VERIFIED
- 2.2-C25: prior partially_verified (verification-b2.json) -> now UNVERIFIED
- 2.3-C06: prior partially_verified (verification.json) -> now VERIFIED
- 2.3-C07: prior verified (verification-b5.json) -> now PARTIALLY VERIFIED
- 2.3-C19: prior unverifiable (verification-b3.json) -> now PARTIALLY VERIFIED
- 2.3-C22: prior partially_verified (verification-b6.json) -> now VERIFIED
- 2.3-C23: prior partially_verified (verification-b4.json) -> now VERIFIED
- 2.4-C07: prior verified (verification-b5.json) -> now PARTIALLY VERIFIED
- 2.4-C14: prior partially_verified (verification-b3.json) -> now VERIFIED
- 2.4-C19: prior partially_verified (verification-b6.json) -> now VERIFIED
- 2.4-C20: prior partially_verified (verification-b5.json) -> now UNVERIFIED
- 2.4-C21: prior partially_verified (verification-b6.json) -> now VERIFIED
- 2.4-C23: prior partially_verified (verification-b3.json) -> now VERIFIED
- 2.4-C25: prior partially_verified (verification-b3.json) -> now VERIFIED
- 2.4-C29: prior partially_verified (verification-b4.json) -> now VERIFIED
- 2.4-C35: prior verified (verification-b6.json) -> now PARTIALLY VERIFIED
- 2.4-C39: prior partially_verified (verification-b6.json) -> now VERIFIED
- 2.5-C04: prior verified (verification-b2.json) -> now PARTIALLY VERIFIED
- 2.5-C06: prior verified (verification-b5.json) -> now PARTIALLY VERIFIED
- 2.5-C07: prior verified (verification-b5.json) -> now PARTIALLY VERIFIED
- 2.5-C09: prior partially_verified (verification-b3.json) -> now VERIFIED
- 2.5-C13: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 2.5-C18: prior partially_verified (verification-b6.json) -> now VERIFIED
- 2.5-C19: prior partially_verified (verification-b6.json) -> now VERIFIED
- 2.5-C20: prior partially_verified (verification-b5.json) -> now VERIFIED

## Contradictions and proposed corrections (not applied; route through the existing pipeline)


## UNVERIFIED

2.1-C02 (Unskilled attacker), 2.1-C03 (Hacktivist), 2.1-C05 (Organized crime), 2.1-C06 (Shadow IT), 2.1-C11 (Espionage), 2.1-C13 (Blackmail), 2.1-C15 (Philosophical/political beliefs), 2.1-C16 (Ethical), 2.1-C17 (Revenge), 2.1-C18 (Disruption/chaos), 2.1-C19 (War), 2.2-C12 (Wired), 2.2-C25 (Pretexting), 2.3-C08 (Cloud-specific), 2.3-C13 (Legacy), 2.4-C05 (Bloatware), 2.4-C10 (Physical brute force), 2.4-C11 (RFID cloning), 2.4-C12 (Environmental), 2.4-C20 (Malicious code), 2.4-C34 (Blocked content), 2.4-C37 (Resource inaccessibility), 2.4-C38 (Out-of-cycle logging), 2.5-C13 (Hardening encryption)

## Method and limits

Public primary sources fetched with curl (raw HTML/text/PDF bytes) into a session scratchpad; PDFs text-extracted with the repo's stdlib tools/pdf_text.py; each recorded quote is checked programmatically as a substring of the fetched text after whitespace/quote normalisation (PDF extraction splits words). Status is VERIFIED only when every substantive factual claim of the definition matched an inspected quote (illustrative examples excepted); PARTIALLY VERIFIED when the core matched but at least one claim did not; UNVERIFIED when no usable primary source was inspected; CONTRADICTED when an inspected source states otherwise. Only the term being looked up was sent in requests. No curriculum or question files were edited.

- AI-agent review; no SME/human verification. Agreement with earlier AI reviews is not treated as verification.
- PDF quotes come from a stdlib text extraction; typeset text differs trivially (split words, dropped apostrophes).
- Vendor documentation (Microsoft, Apple) verifies product-specific behavior only.
- Glossary pages and live vendor/OWASP pages may change; fetched_sha256 identifies the inspected bytes (not stored in the repo).
- Impact analysis is limited to items mapped to the concept by concept_id; distractors referencing a concept from other items are not traced.
- The CompTIA objectives PDF is a scope source only and was not used to verify any definition.

## Sources inspected

- NIST SP 800-30 Rev. 1, Guide for Conducting Risk Assessments (Rev. 1, September 2012) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-30r1.pdf>
- NIST CSRC Glossary: advanced persistent threat (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/advanced_persistent_threat>
- NIST CSRC Glossary: insider threat (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/insider_threat>
- NIST CSRC Glossary: insider (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/insider>
- NIST CSRC Glossary: exfiltration (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/exfiltration>
- NIST CSRC Glossary: denial of service (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/denial_of_service>
- MITRE ATT&CK T1657: Financial Theft (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1657/>
- MITRE ATT&CK T1496: Resource Hijacking (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1496/>
- MITRE ATT&CK T1566: Phishing (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1566/>
- MITRE ATT&CK T1660: Phishing (Mobile) (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1660/>
- MITRE ATT&CK T1534: Internal Spearphishing (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1534/>
- MITRE ATT&CK T1566.003: Phishing: Spearphishing via Service (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1566/003/>
- MITRE ATT&CK T1566.004: Phishing: Spearphishing Voice (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1566/004/>
- NIST CSRC Glossary: removable media (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/removable_media>
- MITRE ATT&CK T1091: Replication Through Removable Media (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1091/>
- MITRE ATT&CK T1200: Hardware Additions (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1200/>
- NIST CSRC Glossary: attack surface (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/attack_surface>
- NIST SP 800-92, Guide to Computer Security Log Management (September 2006) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-92.pdf>
- NIST SP 800-40 Rev. 4, Guide to Enterprise Patch Management Planning: Preventive Maintenance for Technology (Rev. 4, April 2022) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-40r4.pdf>
- NIST SP 800-153, Guidelines for Securing Wireless Local Area Networks (WLANs) (February 2012) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-153.pdf>
- NIST CSRC Glossary: Bluetooth (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/bluetooth>
- MITRE ATT&CK T1078.001: Valid Accounts: Default Accounts (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1078/001/>
- MITRE ATT&CK T1199: Trusted Relationship (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1199/>
- NIST CSRC Glossary: vendor (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/vendor>
- MITRE ATT&CK T1195: Supply Chain Compromise (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1195/>
- NIST CSRC Glossary: supplier (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/supplier>
- NIST CSRC Glossary: phishing (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/phishing>
- NIST CSRC Glossary: disinformation (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/disinformation>
- MITRE ATT&CK T1684.001: Impersonation (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1684/001/>
- IC3 Public Service Announcement I-091124-PSA: Business Email Compromise: The $55 Billion Scam (September 11, 2024) <https://www.ic3.gov/PSA/2024/PSA240911>
- NIST CSRC Glossary: watering hole (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/watering_hole>
- MITRE ATT&CK T1583.001: Acquire Infrastructure: Domains (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1583/001/>
- NIST CSRC Glossary: supply chain (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/supply_chain>
- NIST CSRC Glossary: supply chain attack (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/supply_chain_attack>
- NIST CSRC Glossary: social engineering (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/social_engineering>
- MITRE ATT&CK T1055: Process Injection (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1055/>
- NIST CSRC Glossary: buffer overflow (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/buffer_overflow>
- CWE-362: Concurrent Execution using Shared Resource with Improper Synchronization ('Race Condition') (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/362.html>
- CWE-367: Time-of-check Time-of-use (TOCTOU) Race Condition (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/367.html>
- CWE-494: Download of Code Without Integrity Check (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/494.html>
- MITRE ATT&CK T1068: Exploitation for Privilege Escalation (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1068/>
- NIST CSRC Glossary: SQL injection (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/sql_injection>
- NIST CSRC Glossary: cross site scripting (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/cross_site_scripting>
- NIST CSRC Glossary: firmware (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/firmware>
- NIST SP 800-125, Guide to Security for Full Virtualization Technologies (January 2011) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-125.pdf>
- NIST CSRC Glossary: object reuse (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/object_reuse>
- CWE-226: Sensitive Information in Resource Not Removed Before Reuse (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/226.html>
- MITRE ATT&CK T1195.003: Supply Chain Compromise: Compromise Hardware Supply Chain (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1195/003/>
- MITRE ATT&CK T1195.002: Supply Chain Compromise: Compromise Software Supply Chain (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1195/002/>
- CWE-327: Use of a Broken or Risky Cryptographic Algorithm (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/327.html>
- NIST CSRC Glossary: misconfiguration (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/misconfiguration>
- NIST CSRC Glossary: zero day attack (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/zero_day_attack>
- NIST SP 800-124 Rev. 2, Guidelines for Managing the Security of Mobile Devices in the Enterprise (Rev. 2, May 2023) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-124r2.pdf>
- NIST SP 800-163 Rev. 1, Vetting the Security of Mobile Applications (Rev. 1, April 2019) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-163r1.pdf>
- MITRE ATT&CK T1486: Data Encrypted for Impact (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1486/>
- NIST CSRC Glossary: trojan horse (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/trojan_horse>
- NIST CSRC Glossary: worm (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/worm>
- NIST CSRC Glossary: spyware (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/spyware>
- NIST CSRC Glossary: virus (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/virus>
- MITRE ATT&CK T1056.001: Input Capture: Keylogging (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1056/001/>
- NIST CSRC Glossary: logic bomb (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/logic_bomb>
- NIST CSRC Glossary: rootkit (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/rootkit>
- NIST CSRC Glossary: distributed denial of service (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/distributed_denial_of_service>
- MITRE ATT&CK T1498.002: Network Denial of Service: Reflection Amplification (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1498/002/>
- NIST SP 800-81 Rev. 3, Secure Domain Name System (DNS) Deployment Guide (Rev. 3, March 2026) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-81r3.pdf>
- MITRE ATT&CK T1071.004: Application Layer Protocol: DNS (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1071/004/>
- MITRE ATT&CK T1557.004: Adversary-in-the-Middle: Evil Twin (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1557/004/>
- NIST CSRC Glossary: man-in-the-middle attack (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/man_in_the_middle_attack>
- MITRE ATT&CK T1557: Adversary-in-the-Middle (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1557/>
- MITRE ATT&CK T1550: Use Alternate Authentication Material (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1550/>
- NIST CSRC Glossary: replay attack (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/replay_attack>
- CWE-74: Improper Neutralization of Special Elements in Output Used by a Downstream Component ('Injection') (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/74.html>
- RFC 4949, Internet Security Glossary, Version 2 (August 2007 (Informational)) <https://www.rfc-editor.org/rfc/rfc4949.txt>
- CWE-294: Authentication Bypass by Capture-replay (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/294.html>
- CWE-269: Improper Privilege Management (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/269.html>
- CWE-352: Cross-Site Request Forgery (CSRF) (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/352.html>
- CWE-918: Server-Side Request Forgery (SSRF) (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/918.html>
- NIST CSRC Glossary: cross site request forgery (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/cross_site_request_forgery>
- CWE-22: Improper Limitation of a Pathname to a Restricted Directory ('Path Traversal') (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/22.html>
- CWE-757: Selection of Less-Secure Algorithm During Negotiation ('Algorithm Downgrade') (live page, retrieved 2026-11-09) <https://cwe.mitre.org/data/definitions/757.html>
- NIST CSRC Glossary: collision (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/collision>
- MITRE ATT&CK T1110.003: Brute Force: Password Spraying (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1110/003/>
- MITRE ATT&CK T1110: Brute Force (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1110/>
- NIST CSRC Glossary: password cracking (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/password_cracking>
- NIST SP 800-63B-4, Digital Identity Guidelines: Authentication and Authenticator Management (July 2025) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63B-4.pdf>
- NIST SP 800-53 Rev. 5, Security and Privacy Controls for Information Systems and Organizations (Rev. 5, September 2020 (includes updates as of 12-10-2020)) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf>
- NIST CSRC Glossary: indicators of compromise (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/indicator_of_compromise>
- MITRE ATT&CK T1070: Indicator Removal (live page (ATT&CK v18 era), retrieved 2026-11-09) <https://attack.mitre.org/techniques/T1070/>
- NIST CSRC Glossary: access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/access_control>
- NIST CSRC Glossary: application allowlisting (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/application_allowlisting>
- NIST CSRC Glossary: isolation (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/isolation>
- NIST CSRC Glossary: encryption (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/encryption>
- NIST CSRC Glossary: least privilege (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/least_privilege>
- NIST SP 800-88 Rev. 2, Guidelines for Media Sanitization (Rev. 2, September 2025) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-88r2.pdf>
- NIST CSRC Glossary: access control list (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/access_control_list>
- NIST SP 800-41 Rev. 1, Guidelines on Firewalls and Firewall Policy (Rev. 1, September 2009) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-41r1.pdf>
- NIST CSRC Glossary: permission (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/permission>
- NIST CSRC Glossary: host-based firewall (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/host_based_firewall>
- NIST SP 800-94, Guide to Intrusion Detection and Prevention Systems (IDPS) (February 2007) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-94.pdf>
- NIST CSRC Glossary: hardening (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/hardening>
