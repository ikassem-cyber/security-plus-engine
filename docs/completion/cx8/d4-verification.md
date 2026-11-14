# CX-8 Domain 4 definition verification (2026-11-09, W-CX8)

AI-agent source check against fetched, inspected public primary sources; not SME/human verification. Processed **216 of 216** Domain 4 definitions (objectives: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9). Full records: `d4-verification.json`. No curriculum or question file was edited.

## Summary

| Status | Processed (216) | Of these, previously lacking an inspected source (172) |
|---|---|---|
| VERIFIED | 91 | 62 |
| PARTIALLY VERIFIED | 83 | 71 |
| CONTRADICTED | 1 | 1 |
| UNVERIFIED | 41 | 38 |

- Quote-match failures: 0.
- Proposed corrections: 2.

## By objective

| Objective | VERIFIED | PARTIALLY | CONTRADICTED | UNVERIFIED |
|---|---|---|---|---|
| 4.1 | 9 | 12 | 1 | 11 |
| 4.2 | 3 | 6 | 0 | 1 |
| 4.3 | 15 | 15 | 0 | 3 |
| 4.4 | 9 | 9 | 0 | 2 |
| 4.5 | 16 | 10 | 0 | 6 |
| 4.6 | 21 | 12 | 0 | 3 |
| 4.7 | 1 | 7 | 0 | 13 |
| 4.8 | 12 | 6 | 0 | 2 |
| 4.9 | 5 | 6 | 0 | 0 |

## Per-definition status

| Concept | Name | Status | Prior (C1) category | Main source(s) | Items mapped |
|---|---|---|---|---|---|
| 4.1-C34 | Secure baselines | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: baseline configuration | 8 |
| 4.1-C02 | Establish baseline | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-70 Rev. 4, National Checklist Progra; NIST gl: baseline configuration | 6 |
| 4.1-C03 | Deploy baseline | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 4.1-C04 | Maintain baseline | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 4.1-C05 | Mobile devices | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-124 Rev. 2, Guidelines for Managing  | 5 |
| 4.1-C06 | Workstations | UNVERIFIED | prior_ai_inspected_partial | none located | 7 |
| 4.1-C07 | Switches | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 4.1-C08 | Routers | UNVERIFIED | prior_ai_inspected_partial | none located | 7 |
| 4.1-C09 | Cloud infrastructure | UNVERIFIED | prior_ai_inspected_partial | none located | 8 |
| 4.1-C10 | Servers | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-123, Guide to General Server Securit | 5 |
| 4.1-C11 | ICS/SCADA | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: industrial control system; NIST gl: supervisory control and data acquisitio | 8 |
| 4.1-C12 | Embedded systems | UNVERIFIED | prior_ai_inspected_partial | none located | 5 |
| 4.1-C13 | RTOS | UNVERIFIED | prior_ai_inspected_verified | none located | 5 |
| 4.1-C14 | IoT devices | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: Internet of Things | 7 |
| 4.1-C15 | Site surveys | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 4.1-C16 | Heat maps | UNVERIFIED | prior_checked_no_primary_found | none located | 8 |
| 4.1-C17 | MDM | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-124 Rev. 2, Guidelines for Managing ; NIST gl: mobile device management | 7 |
| 4.1-C18 | BYOD | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-124 Rev. 2, Guidelines for Managing  | 7 |
| 4.1-C19 | COPE | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: corporate-owned personally enabled | 7 |
| 4.1-C20 | CYOD | CONTRADICTED | prior_checked_no_primary_found | NIST SP 800-124 Rev. 2, Guidelines for Managing  | 8 |
| 4.1-C21 | Cellular | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-187, Guide to LTE Security | 7 |
| 4.1-C22 | Wi-Fi | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-153, Guidelines for Securing Wireles | 5 |
| 4.1-C23 | Bluetooth | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: Bluetooth | 6 |
| 4.1-C24 | WPA3 | UNVERIFIED | prior_ai_inspected_verified | none located | 8 |
| 4.1-C25 | AAA/RADIUS | VERIFIED | prior_ai_inspected_verified | RFC 2865, Remote Authentication Dial In User Ser; RFC 2866, RADIUS Accounting | 7 |
| 4.1-C26 | Cryptographic protocols | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-97, Establishing Wireless Robust Sec | 6 |
| 4.1-C27 | Authentication protocols | VERIFIED | prior_ai_inspected_verified | NIST gl: Extensible Authentication Protocol; RFC 3748, Extensible Authentication Protocol (EA | 11 |
| 4.1-C28 | Input validation | VERIFIED | prior_ai_inspected_verified | OWASP Cheat Sheet Series: Input Validation Cheat | 7 |
| 4.1-C29 | Secure cookies | VERIFIED | prior_ai_inspected_verified | MDN: Using HTTP cookies; RFC 6265, HTTP State Management Mechanism | 7 |
| 4.1-C30 | Static code analysis | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 4.1-C31 | Code signing | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST Cybersecurity White Paper, Security Conside | 6 |
| 4.1-C32 | Sandboxing | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: sandbox | 8 |
| 4.1-C33 | Monitoring | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-137, Information Security Continuous | 6 |
| 4.2-C01 | Acquisition/procurement | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: acquisition | 6 |
| 4.2-C02 | Ownership | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: information owner | 6 |
| 4.2-C03 | Classification | UNVERIFIED | prior_ai_inspected_partial | none located | 5 |
| 4.2-C04 | Inventory | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: inventory | 5 |
| 4.2-C05 | Enumeration | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 5 |
| 4.2-C10 | Disposal/decommissioning | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST SP 800-88 Rev. 2, Guidelines for Media Sani | 7 |
| 4.2-C06 | Sanitization | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-88 Rev. 2, Guidelines for Media Sani; NIST gl: sanitization | 8 |
| 4.2-C07 | Destruction | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-88 Rev. 2, Guidelines for Media Sani | 6 |
| 4.2-C08 | Certification | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-88 Rev. 2, Guidelines for Media Sani | 5 |
| 4.2-C09 | Data retention | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 5 |
| 4.3-C01 | Vulnerability scan | VERIFIED | prior_ai_inspected_verified | NIST SP 800-115, Technical Guide to Information ; NIST gl: vulnerability scanning | 9 |
| 4.3-C02 | Static analysis | VERIFIED | prior_ai_inspected_partial | NISTIR 8397, Guidelines on Minimum Standards for; OWASP Community: Source Code Analysis Tools | 6 |
| 4.3-C03 | Dynamic analysis | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NISTIR 8397, Guidelines on Minimum Standards for | 6 |
| 4.3-C04 | Package monitoring | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: software bill of materials; NISTIR 8397, Guidelines on Minimum Standards for | 7 |
| 4.3-C33 | Threat feed | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-150, Guide to Cyber Threat Informati; NIST gl: threat intelligence | 7 |
| 4.3-C05 | OSINT threat feeds | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-150, Guide to Cyber Threat Informati | 6 |
| 4.3-C06 | Proprietary/third-party feeds | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-150, Guide to Cyber Threat Informati | 6 |
| 4.3-C07 | Information-sharing organizations | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-150, Guide to Cyber Threat Informati; NIST gl: information sharing and analysis organi | 7 |
| 4.3-C08 | Dark web sources | UNVERIFIED | prior_ai_inspected_partial | none located | 7 |
| 4.3-C09 | Penetration testing | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: penetration testing | 6 |
| 4.3-C10 | Responsible disclosure | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-216, Recommendations for Federal Vul; NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 4.3-C11 | Bug bounty | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-216, Recommendations for Federal Vul; NIST gl: bug bounty | 6 |
| 4.3-C12 | System/process audit | VERIFIED | prior_ai_inspected_partial | NIST gl: audit; NIST gl: security audit | 6 |
| 4.3-C13 | Confirmation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-216, Recommendations for Federal Vul | 7 |
| 4.3-C14 | False positive | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: false positive | 8 |
| 4.3-C15 | False negative | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: false negative | 7 |
| 4.3-C16 | Prioritization | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch | 7 |
| 4.3-C17 | CVSS | VERIFIED | cited_at_authoring_no_inspection_record | Common Vulnerability Scoring System version 4.0:; FIRST: Common Vulnerability Scoring System SIG (; NIST gl: Common Vulnerability Scoring System | 9 |
| 4.3-C18 | CVE | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: Common Vulnerabilities and Exposures | 6 |
| 4.3-C19 | Vulnerability classification | VERIFIED | prior_ai_inspected_verified | CWE: About CWE; NIST gl: Common Weakness Enumeration | 6 |
| 4.3-C20 | Exposure factor | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.3-C21 | Environmental variables | VERIFIED | prior_ai_inspected_verified | Common Vulnerability Scoring System version 4.0: | 8 |
| 4.3-C22 | Industry/organizational impact | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-30 Rev. 1, Guide for Conducting Risk; NIST gl: impact | 7 |
| 4.3-C23 | Risk tolerance | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: risk tolerance | 7 |
| 4.3-C24 | Patching | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch; NIST gl: patch | 9 |
| 4.3-C25 | Insurance | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch | 6 |
| 4.3-C26 | Segmentation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-207, Zero Trust Architecture; NIST SP 800-40 Rev. 4, Guide to Enterprise Patch | 6 |
| 4.3-C27 | Compensating controls | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: compensating controls | 7 |
| 4.3-C28 | Exceptions and exemptions | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch | 7 |
| 4.3-C29 | Rescanning | UNVERIFIED | prior_ai_inspected_partial | none located | 7 |
| 4.3-C30 | Audit | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST gl: security audit | 8 |
| 4.3-C31 | Verification | VERIFIED | prior_ai_inspected_verified | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch | 6 |
| 4.3-C32 | Reporting | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-40 Rev. 4, Guide to Enterprise Patch | 6 |
| 4.4-C01 | Systems | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 5 |
| 4.4-C02 | Applications | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.4-C03 | Infrastructure | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.4-C04 | Log aggregation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-92, Guide to Computer Security Log M | 8 |
| 4.4-C05 | Alerting | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-92, Guide to Computer Security Log M | 6 |
| 4.4-C06 | Scanning | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-137, Information Security Continuous; NIST SP 800-53 Rev. 5, Security and Privacy Cont | 6 |
| 4.4-C07 | Reporting | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-92, Guide to Computer Security Log M | 7 |
| 4.4-C08 | Archiving | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-92, Guide to Computer Security Log M; NIST gl: archive | 6 |
| 4.4-C09 | Alert response and validation | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-61 Rev. 2, Computer Security Inciden; NIST SP 800-61 Rev. 3, Incident Response Recomme | 8 |
| 4.4-C10 | Quarantine | VERIFIED | prior_ai_inspected_partial | NIST SP 800-83 Rev. 1, Guide to Malware Incident | 7 |
| 4.4-C11 | Alert tuning | VERIFIED | prior_ai_inspected_partial | NIST SP 800-94, Guide to Intrusion Detection and | 8 |
| 4.4-C12 | SCAP | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: Security Content Automation Protocol | 9 |
| 4.4-C13 | Benchmarks | VERIFIED | prior_ai_inspected_verified | CIS Benchmarks (landing page); NIST SP 800-70 Rev. 4, National Checklist Progra | 7 |
| 4.4-C14 | Agents/agentless | VERIFIED | prior_ai_inspected_verified | NIST SP 800-92, Guide to Computer Security Log M | 8 |
| 4.4-C20 | Vulnerability scanners | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: vulnerability scanner | 5 |
| 4.4-C15 | SIEM | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-92, Guide to Computer Security Log M; NIST gl: security information and event manageme | 9 |
| 4.4-C16 | Antivirus | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-83 Rev. 1, Guide to Malware Incident; NIST gl: antivirus software | 5 |
| 4.4-C17 | DLP | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: data loss prevention | 6 |
| 4.4-C18 | SNMP traps | VERIFIED | prior_ai_inspected_verified | RFC 3411, An Architecture for Describing SNMP Ma; RFC 3416, Version 2 of the Protocol Operations f | 6 |
| 4.4-C19 | NetFlow | VERIFIED | cited_at_authoring_no_inspection_record | RFC 3954, Cisco Systems NetFlow Services Export  | 9 |
| 4.5-C29 | Firewall | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-41 Rev. 1, Guidelines on Firewalls a; NIST gl: firewall | 7 |
| 4.5-C02 | Firewall rules | VERIFIED | prior_ai_inspected_partial | NIST SP 800-41 Rev. 1, Guidelines on Firewalls a | 7 |
| 4.5-C03 | Access lists | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: access control list | 7 |
| 4.5-C04 | Ports/protocols | VERIFIED | prior_ai_inspected_verified | IANA Service Name and Transport Protocol Port Nu; NIST SP 800-41 Rev. 1, Guidelines on Firewalls a | 7 |
| 4.5-C05 | Screened subnets | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: demilitarized zone | 7 |
| 4.5-C30 | IDS/IPS | VERIFIED | prior_ai_inspected_verified | NIST gl: intrusion detection system; NIST gl: intrusion prevention system | 8 |
| 4.5-C06 | Trends | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-123, Guide to General Server Securit | 5 |
| 4.5-C07 | Signatures | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: attack signature; NIST gl: signature | 5 |
| 4.5-C31 | Web filter | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-41 Rev. 1, Guidelines on Firewalls a | 5 |
| 4.5-C08 | Agent-based filtering | UNVERIFIED | prior_checked_no_primary_found | none located | 5 |
| 4.5-C09 | Centralized proxy | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-41 Rev. 1, Guidelines on Firewalls a; NIST gl: proxy | 8 |
| 4.5-C10 | URL scanning | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 4.5-C11 | Content categorization | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.5-C12 | Block rules | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-81 Rev. 3, Secure Domain Name System | 8 |
| 4.5-C13 | Reputation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-81 Rev. 3, Secure Domain Name System | 6 |
| 4.5-C14 | Group Policy | VERIFIED | prior_ai_inspected_verified | Microsoft Learn: Group Policy overview for Windo | 9 |
| 4.5-C15 | SELinux | VERIFIED | prior_ai_inspected_partial | NIST gl: mandatory access control; The SELinux Notebook: Mandatory Access Control; The SELinux Notebook: SELinux Overview | 6 |
| 4.5-C01 | HTTPS | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: Hypertext Transfer Protocol Secure; RFC 9110, HTTP Semantics | 6 |
| 4.5-C16 | Protocol selection | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-113, Guide to SSL VPNs; NIST SP 800-97, Establishing Wireless Robust Sec | 12 |
| 4.5-C17 | Port selection | PARTIALLY VERIFIED | prior_ai_inspected_partial | IANA Service Name and Transport Protocol Port Nu; RFC 8314, Cleartext Considered Obsolete: Use of  | 9 |
| 4.5-C18 | Transport method | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-113, Guide to SSL VPNs | 5 |
| 4.5-C19 | DNS filtering | VERIFIED | prior_ai_inspected_verified | NIST SP 800-81 Rev. 3, Secure Domain Name System | 6 |
| 4.5-C32 | Email security | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-177 Rev. 1, Trustworthy Email | 8 |
| 4.5-C20 | DMARC | VERIFIED | cited_at_authoring_no_inspection_record | RFC 7489, Domain-based Message Authentication, R | 8 |
| 4.5-C21 | DKIM | VERIFIED | cited_at_authoring_no_inspection_record | RFC 6376, DomainKeys Identified Mail (DKIM) Sign | 8 |
| 4.5-C22 | SPF | VERIFIED | cited_at_authoring_no_inspection_record | RFC 7208, Sender Policy Framework (SPF) for Auth | 7 |
| 4.5-C23 | Email gateway | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 4.5-C24 | File integrity monitoring | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 4.5-C25 | DLP | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: data loss prevention | 6 |
| 4.5-C26 | NAC | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-97, Establishing Wireless Robust Sec; NIST gl: network access control | 6 |
| 4.5-C27 | EDR/XDR | UNVERIFIED | prior_ai_inspected_partial | none located | 8 |
| 4.5-C28 | User behavior analytics | UNVERIFIED | prior_ai_inspected_partial | none located | 8 |
| 4.6-C01 | Provisioning/de-provisioning | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 4.6-C02 | Permission assignments | VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 4.6-C03 | Identity proofing | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: identity proofing | 7 |
| 4.6-C04 | Federation | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: federation | 6 |
| 4.6-C05 | SSO | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: single sign-on | 7 |
| 4.6-C06 | Interoperability | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST gl: interoperability | 6 |
| 4.6-C07 | Attestation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: attestation | 6 |
| 4.6-C08 | LDAP | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | IANA Service Name and Transport Protocol Port Nu; RFC 4511, Lightweight Directory Access Protocol  | 7 |
| 4.6-C09 | OAuth | VERIFIED | cited_at_authoring_no_inspection_record | RFC 6749, The OAuth 2.0 Authorization Framework | 8 |
| 4.6-C10 | SAML | VERIFIED | prior_ai_inspected_verified | OASIS Security Assertion Markup Language (SAML)  | 7 |
| 4.6-C11 | Mandatory | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: mandatory access control | 6 |
| 4.6-C12 | Discretionary | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: discretionary access control | 6 |
| 4.6-C13 | Role-based | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: role-based access control | 7 |
| 4.6-C14 | Rule-based | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.6-C15 | Attribute-based | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: attribute-based access control | 7 |
| 4.6-C16 | Time-of-day restrictions | VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 6 |
| 4.6-C17 | Least privilege | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: least privilege | 7 |
| 4.6-C18 | Biometrics | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: biometrics | 8 |
| 4.6-C19 | Hard/soft tokens | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-63B-4, Digital Identity Guidelines:  | 6 |
| 4.6-C20 | Security keys | VERIFIED | prior_ai_inspected_partial | Web Authentication: An API for accessing Public  | 6 |
| 4.6-C21 | Something you know | VERIFIED | prior_ai_inspected_verified | NIST SP 800-63B-4, Digital Identity Guidelines:  | 6 |
| 4.6-C22 | Something you have | VERIFIED | prior_ai_inspected_verified | NIST SP 800-63B-4, Digital Identity Guidelines:  | 5 |
| 4.6-C23 | Something you are | VERIFIED | prior_ai_inspected_verified | NIST SP 800-63B-4, Digital Identity Guidelines:  | 6 |
| 4.6-C24 | Somewhere you are | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST SP 800-63B-4, Digital Identity Guidelines:  | 6 |
| 4.6-C25 | Length | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-63B-4, Digital Identity Guidelines:  | 6 |
| 4.6-C26 | Complexity | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-63B-4, Digital Identity Guidelines:  | 6 |
| 4.6-C27 | Reuse | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-63B-4, Digital Identity Guidelines:  | 7 |
| 4.6-C28 | Expiration | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-63B-4, Digital Identity Guidelines:  | 6 |
| 4.6-C29 | Age | VERIFIED | prior_ai_inspected_verified | Microsoft Learn: Maximum password age (security ; Microsoft Learn: Minimum password age (security  | 6 |
| 4.6-C30 | Password managers | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-63B-4, Digital Identity Guidelines:  | 6 |
| 4.6-C31 | Passwordless | PARTIALLY VERIFIED | prior_ai_inspected_partial | Web Authentication: An API for accessing Public  | 6 |
| 4.6-C32 | Just-in-time permissions | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-160 Vol. 2 Rev. 1, Developing Cyber-; NIST SP 800-53 Rev. 5, Security and Privacy Cont | 6 |
| 4.6-C33 | Password vaulting | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.6-C34 | Ephemeral credentials | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: ephemeral key | 7 |
| 4.6-C35 | Multifactor authentication | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: multi-factor authentication | 7 |
| 4.6-C36 | Privileged access management tools | UNVERIFIED | prior_checked_no_primary_found | none located | 8 |
| 4.7-C01 | User provisioning | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 6 |
| 4.7-C02 | Resource provisioning | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-204C, Implementation of DevSecOps fo | 6 |
| 4.7-C03 | Guard rails | PARTIALLY VERIFIED | prior_ai_inspected_partial | Microsoft Learn: What is Azure Policy? | 6 |
| 4.7-C04 | Security groups | PARTIALLY VERIFIED | prior_ai_inspected_partial | Amazon VPC User Guide: Control traffic to your A | 6 |
| 4.7-C05 | Ticket creation | UNVERIFIED | prior_checked_no_primary_found | none located | 5 |
| 4.7-C06 | Escalation | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.7-C07 | Enable/disable services and access | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 4.7-C08 | Continuous integration and testing | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-204C, Implementation of DevSecOps fo | 6 |
| 4.7-C09 | Integrations and APIs | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: application programming interface | 8 |
| 4.7-C10 | Efficiency/time saving | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.7-C11 | Enforcing baselines | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-204C, Implementation of DevSecOps fo; NIST gl: baseline configuration | 6 |
| 4.7-C12 | Standard infrastructure configurations | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 4.7-C13 | Secure scaling | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.7-C14 | Employee retention | UNVERIFIED | prior_checked_no_primary_found | none located | 5 |
| 4.7-C15 | Reaction time | UNVERIFIED | prior_checked_no_primary_found | none located | 5 |
| 4.7-C16 | Workforce multiplier | UNVERIFIED | prior_checked_no_primary_found | none located | 5 |
| 4.7-C17 | Complexity | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 4.7-C18 | Cost | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 4.7-C19 | Single point of failure | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-30 Rev. 1, Guide for Conducting Risk | 5 |
| 4.7-C20 | Technical debt | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.7-C21 | Ongoing supportability | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 4.8-C19 | Incident response process | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-61 Rev. 2, Computer Security Inciden; NIST gl: incident response | 8 |
| 4.8-C01 | Preparation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-61 Rev. 2, Computer Security Inciden | 7 |
| 4.8-C08 | Training | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 6 |
| 4.8-C02 | Detection | VERIFIED | prior_ai_inspected_verified | NIST SP 800-61 Rev. 2, Computer Security Inciden | 6 |
| 4.8-C03 | Analysis | VERIFIED | prior_ai_inspected_partial | NIST SP 800-61 Rev. 2, Computer Security Inciden; NIST SP 800-61 Rev. 3, Incident Response Recomme | 8 |
| 4.8-C12 | Threat hunting | VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 4.8-C04 | Containment | VERIFIED | prior_ai_inspected_verified | NIST SP 800-61 Rev. 2, Computer Security Inciden | 9 |
| 4.8-C05 | Eradication | VERIFIED | prior_ai_inspected_partial | NIST SP 800-61 Rev. 2, Computer Security Inciden | 8 |
| 4.8-C06 | Recovery | VERIFIED | prior_ai_inspected_verified | NIST SP 800-61 Rev. 2, Computer Security Inciden | 7 |
| 4.8-C07 | Lessons learned | VERIFIED | prior_ai_inspected_verified | NIST SP 800-61 Rev. 2, Computer Security Inciden | 5 |
| 4.8-C11 | Root cause analysis | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: root cause analysis | 8 |
| 4.8-C09 | Tabletop exercise | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: tabletop exercise | 5 |
| 4.8-C10 | Simulation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: functional exercise | 6 |
| 4.8-C20 | Digital forensics | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: digital forensics | 8 |
| 4.8-C13 | Legal hold | UNVERIFIED | prior_ai_inspected_verified | none located | 6 |
| 4.8-C17 | Preservation | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-86, Guide to Integrating Forensic Te | 8 |
| 4.8-C15 | Acquisition | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-72, Guidelines on PDA Forensics; NIST gl: forensic copy | 8 |
| 4.8-C14 | Chain of custody | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: chain of custody | 5 |
| 4.8-C16 | Reporting | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-86, Guide to Integrating Forensic Te | 5 |
| 4.8-C18 | E-discovery | UNVERIFIED | prior_ai_inspected_partial | none located | 7 |
| 4.9-C01 | Firewall logs | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-86, Guide to Integrating Forensic Te; NIST gl: firewall; NIST gl: log | 8 |
| 4.9-C05 | IPS/IDS logs | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-61 Rev. 2, Computer Security Inciden; NIST gl: intrusion detection system; NIST gl: intrusion prevention system | 7 |
| 4.9-C02 | Application logs | VERIFIED | prior_ai_inspected_verified | NIST SP 800-92, Guide to Computer Security Log M | 7 |
| 4.9-C03 | Endpoint logs | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-92, Guide to Computer Security Log M | 9 |
| 4.9-C04 | OS-specific security logs | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-92, Guide to Computer Security Log M; NIST gl: audit log | 9 |
| 4.9-C06 | Network logs | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-92, Guide to Computer Security Log M | 8 |
| 4.9-C07 | Metadata | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: metadata | 8 |
| 4.9-C11 | Packet captures | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-86, Guide to Integrating Forensic Te | 7 |
| 4.9-C08 | Vulnerability scans | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: vulnerability scanning | 7 |
| 4.9-C09 | Automated reports | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-92, Guide to Computer Security Log M | 6 |
| 4.9-C10 | Dashboards | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-137, Information Security Continuous | 5 |

## Differences from earlier AI records (docs/phase3/c1)

- 4.1-C03: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 4.1-C04: prior verified (verification-b4.json) -> now PARTIALLY VERIFIED
- 4.1-C06: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 4.1-C07: prior partially_verified (verification.json) -> now UNVERIFIED
- 4.1-C08: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 4.1-C09: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 4.1-C10: prior verified (verification.json) -> now PARTIALLY VERIFIED
- 4.1-C12: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 4.1-C13: prior verified (verification-b6.json) -> now UNVERIFIED
- 4.1-C15: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 4.1-C20: prior unverifiable (verification-b6.json) -> now CONTRADICTED
- 4.1-C22: prior verified (verification.json) -> now PARTIALLY VERIFIED
- 4.1-C24: prior verified (verification.json) -> now UNVERIFIED
- 4.1-C26: prior verified (verification.json) -> now PARTIALLY VERIFIED
- 4.1-C30: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 4.1-C31: prior verified (verification-b3.json) -> now PARTIALLY VERIFIED
- 4.2-C03: prior partially_verified (verification-b5.json) -> now UNVERIFIED
- 4.2-C08: prior verified (verification-b6.json) -> now PARTIALLY VERIFIED
- 4.2-C09: prior verified (verification-b2.json) -> now PARTIALLY VERIFIED
- 4.3-C02: prior partially_verified (verification-b6.json) -> now VERIFIED
- 4.3-C08: prior partially_verified (verification-b5.json) -> now UNVERIFIED
- 4.3-C12: prior partially_verified (verification-b6.json) -> now VERIFIED
- 4.3-C25: prior unverifiable (verification.json) -> now PARTIALLY VERIFIED
- 4.3-C28: prior unverifiable (verification-b2.json) -> now PARTIALLY VERIFIED
- 4.3-C29: prior partially_verified (verification-b5.json) -> now UNVERIFIED
- 4.3-C30: prior unverifiable (verification-b2.json) -> now PARTIALLY VERIFIED
- 4.4-C01: prior unverifiable (verification-b4.json) -> now PARTIALLY VERIFIED
- 4.4-C09: prior unverifiable (verification-b4.json) -> now PARTIALLY VERIFIED
- 4.4-C10: prior partially_verified (verification-b2.json) -> now VERIFIED
- 4.4-C11: prior partially_verified (verification-b3.json) -> now VERIFIED
- 4.5-C02: prior partially_verified (verification-b2.json) -> now VERIFIED
- 4.5-C06: prior unverifiable (verification-b3.json) -> now PARTIALLY VERIFIED
- 4.5-C31: prior unverifiable (verification-b3.json) -> now PARTIALLY VERIFIED
- 4.5-C10: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 4.5-C15: prior partially_verified (verification.json) -> now VERIFIED
- 4.5-C18: prior verified (verification.json) -> now PARTIALLY VERIFIED
- 4.5-C26: prior verified (verification.json) -> now PARTIALLY VERIFIED
- 4.5-C27: prior partially_verified (verification-b3.json) -> now UNVERIFIED
- 4.5-C28: prior partially_verified (verification-b5.json) -> now UNVERIFIED
- 4.6-C02: prior partially_verified (verification-b4.json) -> now VERIFIED
- 4.6-C06: prior unverifiable (verification-b2.json) -> now PARTIALLY VERIFIED
- 4.6-C20: prior partially_verified (verification-b6.json) -> now VERIFIED
- 4.6-C32: prior verified (verification.json) -> now PARTIALLY VERIFIED
- 4.7-C02: prior verified (verification-b4.json) -> now PARTIALLY VERIFIED
- 4.7-C07: prior partially_verified (verification-b4.json) -> now UNVERIFIED
- 4.7-C12: prior partially_verified (verification-b5.json) -> now UNVERIFIED
- 4.7-C19: prior unverifiable (verification-b4.json) -> now PARTIALLY VERIFIED
- 4.8-C03: prior partially_verified (verification-b3.json) -> now VERIFIED
- 4.8-C12: prior partially_verified (verification-b4.json) -> now VERIFIED
- 4.8-C05: prior partially_verified (verification-b2.json) -> now VERIFIED
- 4.8-C13: prior verified (verification-b2.json) -> now UNVERIFIED
- 4.8-C16: prior verified (verification-b3.json) -> now PARTIALLY VERIFIED
- 4.8-C18: prior partially_verified (verification-b2.json) -> now UNVERIFIED
- 4.9-C09: prior unverifiable (verification-b3.json) -> now PARTIALLY VERIFIED
- 4.9-C10: prior unverifiable (verification-b3.json) -> now PARTIALLY VERIFIED

## Contradictions and proposed corrections (not applied; route through the existing pipeline)

- **4.1-C20 CYOD** (CONTRADICTED): CONTRADICTION on ownership: the lesson says the organization 'usually buys and manages' CYOD devices; NIST SP 800-124 Rev. 2 describes a CYOD device as purchased by the employee from an enterprise-approved list. Both agree on the defining feature (selection from an approved list). Industry usage varies and Security+ study materials commonly describe CYOD as organization-purchased, so this is a source disagreement that needs an SME/editorial decision; it was missed by the earlier C1 check (no primary found).
  - Proposed: Choose your own device: a deployment model in which employees select a device from a list of organization-approved models. Ownership varies by program: NIST SP 800-124 Rev. 2 describes the employee purchasing the approved device, while many organizations buy and manage it themselves.
  - Affected: Key directly asserts organization ownership as the general rule: Q0916 (knowledge check, key 'The organization'). Option/explanation text stating CYOD is company-bought/owned in general: Q0865, Q0869, Q0870, Q0914, Q4436. Scenario-stated ownership (consistent within the item, lower risk): Q2484, Q3192, Q5429, Q6211. Re-review via the existing pipeline; do not edit learner history.
- **4.6-C25 Length** (PARTIALLY VERIFIED): All numeric requirements verified. Wording nuance: the lesson says length is 'the most important factor'; SP 800-63B-4 says 'a primary factor'.
  - Proposed: OPTIONAL clarification (not an error in exam terms): replace 'the most important factor in password strength' with 'a primary factor in password strength (NIST SP 800-63B-4 Appendix A.2)'. Route through the existing content pipeline only if adopted.
  - Affected: Items mapped to 4.6-C25 (see items_mapped_to_concept) should be checked for 'most important' wording in keys/explanations before adopting.

## UNVERIFIED

4.1-C03 (Deploy baseline), 4.1-C06 (Workstations), 4.1-C07 (Switches), 4.1-C08 (Routers), 4.1-C09 (Cloud infrastructure), 4.1-C12 (Embedded systems), 4.1-C13 (RTOS), 4.1-C15 (Site surveys), 4.1-C16 (Heat maps), 4.1-C24 (WPA3), 4.1-C30 (Static code analysis), 4.2-C03 (Classification), 4.3-C08 (Dark web sources), 4.3-C20 (Exposure factor), 4.3-C29 (Rescanning), 4.4-C02 (Applications), 4.4-C03 (Infrastructure), 4.5-C08 (Agent-based filtering), 4.5-C10 (URL scanning), 4.5-C11 (Content categorization), 4.5-C23 (Email gateway), 4.5-C27 (EDR/XDR), 4.5-C28 (User behavior analytics), 4.6-C14 (Rule-based), 4.6-C33 (Password vaulting), 4.6-C36 (Privileged access management tools), 4.7-C05 (Ticket creation), 4.7-C06 (Escalation), 4.7-C07 (Enable/disable services and access), 4.7-C10 (Efficiency/time saving), 4.7-C12 (Standard infrastructure configurations), 4.7-C13 (Secure scaling), 4.7-C14 (Employee retention), 4.7-C15 (Reaction time), 4.7-C16 (Workforce multiplier), 4.7-C17 (Complexity), 4.7-C18 (Cost), 4.7-C20 (Technical debt), 4.7-C21 (Ongoing supportability), 4.8-C13 (Legal hold), 4.8-C18 (E-discovery)

## Method and limits

Public primary sources fetched with curl (raw HTML/text/PDF bytes) into a session scratchpad; PDFs text-extracted with the repo's stdlib tools/pdf_text.py; each recorded quote is checked programmatically as a substring of the fetched text after whitespace/quote normalisation (PDF extraction splits words). Status is VERIFIED only when every substantive factual claim of the definition matched an inspected quote (illustrative examples excepted); PARTIALLY VERIFIED when the core matched but at least one claim did not; UNVERIFIED when no usable primary source was inspected; CONTRADICTED when an inspected source states otherwise. Only the term being looked up was sent in requests. No curriculum or question files were edited.

- AI-agent review; no SME/human verification. Agreement with earlier AI reviews is not treated as verification.
- PDF quotes come from a stdlib text extraction; typeset text differs trivially (split words, dropped apostrophes).
- Vendor documentation (Microsoft, Apple) verifies product-specific behavior only.
- Glossary pages and live vendor/OWASP pages may change; fetched_sha256 identifies the inspected bytes (not stored in the repo).
- Impact analysis is limited to items mapped to the concept by concept_id; distractors referencing a concept from other items are not traced.
- The CompTIA objectives PDF is a scope source only and was not used to verify any definition.

## Sources inspected

- NIST CSRC Glossary: baseline configuration (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/baseline_configuration>
- NIST SP 800-70 Rev. 4, National Checklist Program for IT Products: Guidelines for Checklist Users and Developers (Rev. 4, February 2018) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-70r4.pdf>
- NIST SP 800-53 Rev. 5, Security and Privacy Controls for Information Systems and Organizations (Rev. 5, September 2020 (includes updates as of 12-10-2020)) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf>
- NIST SP 800-124 Rev. 2, Guidelines for Managing the Security of Mobile Devices in the Enterprise (Rev. 2, May 2023) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-124r2.pdf>
- NIST SP 800-123, Guide to General Server Security (July 2008) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-123.pdf>
- NIST CSRC Glossary: industrial control system (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/industrial_control_system>
- NIST CSRC Glossary: supervisory control and data acquisition (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/supervisory_control_and_data_acquisition>
- NIST CSRC Glossary: Internet of Things (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/internet_of_things>
- NIST CSRC Glossary: mobile device management (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/mobile_device_management>
- NIST CSRC Glossary: corporate-owned personally enabled (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/corporate_owned_personally_enabled>
- NIST SP 800-187, Guide to LTE Security (December 2017) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-187.pdf>
- NIST SP 800-153, Guidelines for Securing Wireless Local Area Networks (WLANs) (February 2012) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-153.pdf>
- NIST CSRC Glossary: Bluetooth (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/bluetooth>
- RFC 2865, Remote Authentication Dial In User Service (RADIUS) (June 2000 (Draft Standard)) <https://www.rfc-editor.org/rfc/rfc2865.txt>
- RFC 2866, RADIUS Accounting (June 2000 (Informational; updated by RFC 5080 and others)) <https://www.rfc-editor.org/rfc/rfc2866.txt>
- NIST SP 800-97, Establishing Wireless Robust Security Networks: A Guide to IEEE 802.11i (February 2007) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-97.pdf>
- NIST CSRC Glossary: Extensible Authentication Protocol (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/extensible_authentication_protocol>
- RFC 3748, Extensible Authentication Protocol (EAP) (June 2004 (Proposed Standard)) <https://www.rfc-editor.org/rfc/rfc3748.txt>
- OWASP Cheat Sheet Series: Input Validation Cheat Sheet (live page, retrieved 2026-11-09) <https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html>
- RFC 6265, HTTP State Management Mechanism (April 2011 (Proposed Standard)) <https://www.rfc-editor.org/rfc/rfc6265.txt>
- MDN: Using HTTP cookies (live page, retrieved 2026-11-09) <https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies>
- NIST Cybersecurity White Paper, Security Considerations for Code Signing (January 26, 2018) <https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.01262018.pdf>
- NIST CSRC Glossary: sandbox (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/sandbox>
- NIST SP 800-137, Information Security Continuous Monitoring (ISCM) for Federal Information Systems and Organizations (September 2011) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-137.pdf>
- NIST CSRC Glossary: acquisition (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/acquisition>
- NIST CSRC Glossary: information owner (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/information_owner>
- NIST CSRC Glossary: inventory (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/inventory>
- NIST SP 800-88 Rev. 2, Guidelines for Media Sanitization (Rev. 2, September 2025) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-88r2.pdf>
- NIST CSRC Glossary: sanitization (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/sanitization>
- NIST CSRC Glossary: vulnerability scanning (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/vulnerability_scanning>
- NIST SP 800-115, Technical Guide to Information Security Testing and Assessment (September 2008) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-115.pdf>
- NISTIR 8397, Guidelines on Minimum Standards for Developer Verification of Software (October 2021) <https://nvlpubs.nist.gov/nistpubs/ir/2021/NIST.IR.8397.pdf>
- OWASP Community: Source Code Analysis Tools (live page, retrieved 2026-11-09) <https://owasp.org/www-community/Source_Code_Analysis_Tools>
- NIST CSRC Glossary: software bill of materials (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/software_bill_of_materials>
- NIST CSRC Glossary: threat intelligence (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/threat_intelligence>
- NIST SP 800-150, Guide to Cyber Threat Information Sharing (October 2016) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-150.pdf>
- NIST CSRC Glossary: information sharing and analysis organization (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/information_sharing_and_analysis_organization>
- NIST CSRC Glossary: penetration testing (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/penetration_testing>
- NIST SP 800-216, Recommendations for Federal Vulnerability Disclosure Guidelines (May 2023) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-216.pdf>
- NIST CSRC Glossary: bug bounty (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/bug_bounty>
- NIST CSRC Glossary: audit (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/audit>
- NIST CSRC Glossary: security audit (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/security_audit>
- NIST CSRC Glossary: false positive (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/false_positive>
- NIST CSRC Glossary: false negative (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/false_negative>
- NIST SP 800-40 Rev. 4, Guide to Enterprise Patch Management Planning: Preventive Maintenance for Technology (Rev. 4, April 2022) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-40r4.pdf>
- NIST CSRC Glossary: Common Vulnerability Scoring System (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/common_vulnerability_scoring_system>
- Common Vulnerability Scoring System version 4.0: Specification Document (Document Version 1.2, live page retrieved 2026-11-09) <https://www.first.org/cvss/v4.0/specification-document>
- FIRST: Common Vulnerability Scoring System SIG (landing page) (live page, retrieved 2026-11-09) <https://www.first.org/cvss/>
- NIST CSRC Glossary: Common Vulnerabilities and Exposures (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/common_vulnerabilities_and_exposures>
- NIST CSRC Glossary: Common Weakness Enumeration (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/common_weakness_enumeration>
- CWE: About CWE (live page, retrieved 2026-11-09) <https://cwe.mitre.org/about/index.html>
- NIST CSRC Glossary: impact (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/impact>
- NIST SP 800-30 Rev. 1, Guide for Conducting Risk Assessments (Rev. 1, September 2012) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-30r1.pdf>
- NIST CSRC Glossary: risk tolerance (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/risk_tolerance>
- NIST CSRC Glossary: patch (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/patch>
- NIST SP 800-207, Zero Trust Architecture (Final, August 2020) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf>
- NIST CSRC Glossary: compensating controls (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/compensating_controls>
- NIST SP 800-92, Guide to Computer Security Log Management (September 2006) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-92.pdf>
- NIST CSRC Glossary: archive (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/archive>
- NIST SP 800-61 Rev. 2, Computer Security Incident Handling Guide (Rev. 2, August 2012) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r2.pdf>
- NIST SP 800-61 Rev. 3, Incident Response Recommendations and Considerations for Cybersecurity Risk Management (Rev. 3, April 2025) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf>
- NIST SP 800-83 Rev. 1, Guide to Malware Incident Prevention and Handling for Desktops and Laptops (Rev. 1, July 2013) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-83r1.pdf>
- NIST SP 800-94, Guide to Intrusion Detection and Prevention Systems (IDPS) (February 2007) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-94.pdf>
- NIST CSRC Glossary: Security Content Automation Protocol (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/security_content_automation_protocol>
- CIS Benchmarks (landing page) (live page, retrieved 2026-11-09) <https://www.cisecurity.org/cis-benchmarks>
- NIST CSRC Glossary: vulnerability scanner (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/vulnerability_scanner>
- NIST CSRC Glossary: security information and event management (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/security_information_and_event_management>
- NIST CSRC Glossary: antivirus software (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/antivirus_software>
- NIST CSRC Glossary: data loss prevention (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/data_loss_prevention>
- RFC 3416, Version 2 of the Protocol Operations for the Simple Network Management Protocol (SNMP) (December 2002 (Internet Standard 62)) <https://www.rfc-editor.org/rfc/rfc3416.txt>
- RFC 3411, An Architecture for Describing SNMP Management Frameworks (December 2002 (Internet Standard 62)) <https://www.rfc-editor.org/rfc/rfc3411.txt>
- RFC 3954, Cisco Systems NetFlow Services Export Version 9 (October 2004 (Informational)) <https://www.rfc-editor.org/rfc/rfc3954.txt>
- NIST CSRC Glossary: firewall (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/firewall>
- NIST SP 800-41 Rev. 1, Guidelines on Firewalls and Firewall Policy (Rev. 1, September 2009) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-41r1.pdf>
- NIST CSRC Glossary: access control list (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/access_control_list>
- IANA Service Name and Transport Protocol Port Number Registry (CSV) (live registry, retrieved 2026-11-09) <https://www.iana.org/assignments/service-names-port-numbers/service-names-port-numbers.csv>
- NIST CSRC Glossary: demilitarized zone (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/demilitarized_zone>
- NIST CSRC Glossary: intrusion detection system (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/intrusion_detection_system>
- NIST CSRC Glossary: intrusion prevention system (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/intrusion_prevention_system>
- NIST CSRC Glossary: signature (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/signature>
- NIST CSRC Glossary: attack signature (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/attack_signature>
- NIST CSRC Glossary: proxy (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/proxy>
- NIST SP 800-81 Rev. 3, Secure Domain Name System (DNS) Deployment Guide (Rev. 3, March 2026) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-81r3.pdf>
- Microsoft Learn: Group Policy overview for Windows Server (live page, retrieved 2026-11-09) <https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/group-policy/group-policy-overview>
- The SELinux Notebook: SELinux Overview (live file (main branch), retrieved 2026-11-09) <https://raw.githubusercontent.com/SELinuxProject/selinux-notebook/main/src/selinux_overview.md>
- The SELinux Notebook: Mandatory Access Control (live file (main branch), retrieved 2026-11-09) <https://raw.githubusercontent.com/SELinuxProject/selinux-notebook/main/src/mac.md>
- NIST CSRC Glossary: mandatory access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/mandatory_access_control>
- NIST CSRC Glossary: Hypertext Transfer Protocol Secure (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/hypertext_transfer_protocol_secure>
- RFC 9110, HTTP Semantics (June 2022 (Internet Standard 97)) <https://www.rfc-editor.org/rfc/rfc9110.txt>
- NIST SP 800-113, Guide to SSL VPNs (July 2008) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-113.pdf>
- RFC 8314, Cleartext Considered Obsolete: Use of TLS for Email Submission and Access (January 2018 (Proposed Standard)) <https://www.rfc-editor.org/rfc/rfc8314.txt>
- NIST SP 800-177 Rev. 1, Trustworthy Email (Rev. 1, February 2019) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-177r1.pdf>
- RFC 7489, Domain-based Message Authentication, Reporting, and Conformance (DMARC) (March 2015 (Informational)) <https://www.rfc-editor.org/rfc/rfc7489.txt>
- RFC 6376, DomainKeys Identified Mail (DKIM) Signatures (September 2011 (Internet Standard 76)) <https://www.rfc-editor.org/rfc/rfc6376.txt>
- RFC 7208, Sender Policy Framework (SPF) for Authorizing Use of Domains in Email, Version 1 (April 2014 (Proposed Standard)) <https://www.rfc-editor.org/rfc/rfc7208.txt>
- NIST CSRC Glossary: network access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/network_access_control>
- NIST CSRC Glossary: identity proofing (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/identity_proofing>
- NIST CSRC Glossary: federation (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/federation>
- NIST CSRC Glossary: single sign-on (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/single_sign_on>
- NIST CSRC Glossary: interoperability (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/interoperability>
- NIST CSRC Glossary: attestation (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/attestation>
- RFC 4511, Lightweight Directory Access Protocol (LDAP): The Protocol (June 2006 (Proposed Standard)) <https://www.rfc-editor.org/rfc/rfc4511.txt>
- RFC 6749, The OAuth 2.0 Authorization Framework (October 2012 (Proposed Standard)) <https://www.rfc-editor.org/rfc/rfc6749.txt>
- OASIS Security Assertion Markup Language (SAML) V2.0 Technical Overview (Committee Draft 02, 25 March 2008) <https://docs.oasis-open.org/security/saml/Post2.0/sstc-saml-tech-overview-2.0.html>
- NIST CSRC Glossary: discretionary access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/discretionary_access_control>
- NIST CSRC Glossary: role-based access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/role_based_access_control>
- NIST CSRC Glossary: attribute-based access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/attribute_based_access_control>
- NIST CSRC Glossary: least privilege (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/least_privilege>
- NIST CSRC Glossary: biometrics (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/biometrics>
- NIST SP 800-63B-4, Digital Identity Guidelines: Authentication and Authenticator Management (July 2025) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63B-4.pdf>
- Web Authentication: An API for accessing Public Key Credentials Level 2 (W3C Recommendation, 8 April 2021) <https://www.w3.org/TR/webauthn-2/>
- Microsoft Learn: Maximum password age (security policy setting) (live page, retrieved 2026-11-09) <https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/maximum-password-age>
- Microsoft Learn: Minimum password age (security policy setting) (live page, retrieved 2026-11-09) <https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/minimum-password-age>
- NIST SP 800-160 Vol. 2 Rev. 1, Developing Cyber-Resilient Systems: A Systems Security Engineering Approach (Rev. 1, December 2021) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-160v2r1.pdf>
- NIST CSRC Glossary: ephemeral key (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/ephemeral_key>
- NIST CSRC Glossary: multi-factor authentication (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/multi_factor_authentication>
- NIST SP 800-204C, Implementation of DevSecOps for a Microservices-based Application with Service Mesh (March 2022) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204C.pdf>
- Microsoft Learn: What is Azure Policy? (live page, retrieved 2026-11-09) <https://learn.microsoft.com/en-us/azure/governance/policy/overview>
- Amazon VPC User Guide: Control traffic to your AWS resources using security groups (live page, retrieved 2026-11-09) <https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html>
- NIST CSRC Glossary: application programming interface (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/application_programming_interface>
- NIST CSRC Glossary: incident response (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/incident_response>
- NIST CSRC Glossary: root cause analysis (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/root_cause_analysis>
- NIST CSRC Glossary: tabletop exercise (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/tabletop_exercise>
- NIST CSRC Glossary: functional exercise (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/functional_exercise>
- NIST CSRC Glossary: digital forensics (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/digital_forensics>
- NIST SP 800-86, Guide to Integrating Forensic Techniques into Incident Response (August 2006) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-86.pdf>
- NIST SP 800-72, Guidelines on PDA Forensics (November 2004) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-72.pdf>
- NIST CSRC Glossary: forensic copy (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/forensic_copy>
- NIST CSRC Glossary: chain of custody (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/chain_of_custody>
- NIST CSRC Glossary: log (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/log>
- NIST CSRC Glossary: audit log (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/audit_log>
- NIST CSRC Glossary: metadata (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/metadata>
