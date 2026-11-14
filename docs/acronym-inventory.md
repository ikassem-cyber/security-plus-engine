# SY0-701 v5.0 acronym inventory

[Official source](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf), PDF pages 17–20; source checksum and retrieval date are recorded in the JSON inventory. The separately reviewable TSV transcription preserves all 327 printed rows, including repeated abbreviations with different expansions. The transcription is agent-checked against the official PDF text; it has no independent human audit. The PDF screenshot service was unavailable.

Implementation is complete for inventory and disposition recording. This does **not** mean all appendix terms have verified study mappings: 22 ambiguous, 111 mapped, 182 supplemental, 12 unresolved.

Mapped means represented in an existing concept/component/keyword; it does not mean the body explicitly names the abbreviation. Supplemental means a generated contextual study link. Ambiguous means overloaded wording, source discrepancy or uncertain interpretation. Unresolved means no specific defensible assignment was selected. An ambiguous entry may list candidate concept IDs; those are not exclusive verified mappings.

Every JSON entry records expansion, source page/row, disposition, related IDs, rationale and notes. Source expansions are retained verbatim in substance (wrapped lines joined); apparent glossary mistakes are not silently corrected. Appendix inclusion of a legacy/weak protocol is not deployment advice. Counts and transcription agreement establish inventory consistency, not technical correctness.

## Open assignments

- Unresolved: AI, CIO, CMS, CSO, CTO, ERP, ISSO, ML, MTU, PBX, SHTTP, UAV. Each was individually reviewed on 2026-11-05; the JSON rationale states the specific reason.
- Ambiguous: CTM (Counter Mode), CVE (Common Vulnerability Enumeration), DMARC (Domain Message Authentication Reporting and Conformance), FIM (File Integrity Management), FTPS (Secured File Transfer Protocol), ISO (International Standards Organization), MAC (Mandatory Access Control), MAC (Media Access Control), MAC (Message Authentication Code), MTTR (Mean Time to Recover), PAM (Privileged Access Management), PAM (Pluggable Authentication Modules), RA (Recovery Agent), RA (Registration Authority), RBAC (Role-based Access Control), RBAC (Rule-based Access Control), RFID (Radio Frequency Identifier), SAN (Storage Area Network), SAN (Subject Alternative Name), SFTP (Secured File Transfer Protocol), SHA (Secure Hashing Algorithm), URL (Universal Resource Locator).

## Complete row inventory

| Row | Term | Official expansion | PDF page | Disposition | Relevant/candidate concept IDs |
|---|---|---|---:|---|---|
| ACR-001 | AAA | Authentication, Authorization, and Accounting | 17 | mapped | 1.2-C05, 1.2-C06, 1.2-C07, 4.1-C25 |
| ACR-002 | ACL | Access Control List | 17 | mapped | 2.5-C11 |
| ACR-003 | AES | Advanced Encryption Standard | 17 | mapped | 1.4-C11 |
| ACR-004 | AES-256 | Advanced Encryption Standards 256-bit | 17 | mapped | 1.4-C11 |
| ACR-005 | AH | Authentication Header | 17 | supplemental | 3.2-C26 |
| ACR-006 | AI | Artificial Intelligence | 17 | unresolved | Unassigned |
| ACR-007 | AIS | Automated Indicator Sharing | 17 | supplemental | 4.3-C07 |
| ACR-008 | ALE | Annualized Loss Expectancy | 17 | mapped | 5.2-C12 |
| ACR-009 | AP | Access Point | 17 | mapped | 4.1-C15 |
| ACR-010 | API | Application Programming Interface | 17 | mapped | 4.7-C09 |
| ACR-011 | APT | Advanced Persistent Threat | 17 | mapped | 2.1-C01 |
| ACR-012 | ARO | Annualized Rate of Occurrence | 17 | mapped | 5.2-C13 |
| ACR-013 | ARP | Address Resolution Protocol | 17 | supplemental | 2.4-C18 |
| ACR-014 | ASLR | Address Space Layout Randomization | 17 | supplemental | 2.3-C02 |
| ACR-015 | ATT&CK | Adversarial Tactics, Techniques, and Common Knowledge | 17 | supplemental | 4.8-C12 |
| ACR-016 | AUP | Acceptable Use Policy | 17 | mapped | 5.1-C03 |
| ACR-017 | AV | Antivirus | 17 | mapped | 4.4-C16 |
| ACR-018 | BASH | Bourne Again Shell | 17 | supplemental | 4.7-C07 |
| ACR-019 | BCP | Business Continuity Planning | 17 | mapped | 5.1-C05 |
| ACR-020 | BGP | Border Gateway Protocol | 17 | supplemental | 4.1-C08 |
| ACR-021 | BIA | Business Impact Analysis | 17 | mapped | 5.2-C30, 5.2-C31, 5.2-C32, 5.2-C33, 5.2-C38 |
| ACR-022 | BIOS | Basic Input/Output System | 17 | supplemental | 2.3-C11 |
| ACR-023 | BPA | Business Partners Agreement | 17 | mapped | 5.3-C14 |
| ACR-024 | BPDU | Bridge Protocol Data Unit | 17 | supplemental | 4.1-C07 |
| ACR-025 | BYOD | Bring Your Own Device | 17 | mapped | 4.1-C18 |
| ACR-026 | CA | Certificate Authority | 17 | mapped | 1.4-C29 |
| ACR-027 | CAPTCHA | Completely Automated Public Turing Test to Tell Computers and Humans Apart | 17 | supplemental | 2.4-C31 |
| ACR-028 | CAR | Corrective Action Report | 17 | supplemental | 4.3-C32 |
| ACR-029 | CASB | Cloud Access Security Broker | 17 | supplemental | 3.2-C28 |
| ACR-030 | CBC | Cipher Block Chaining | 17 | supplemental | 1.4-C14 |
| ACR-031 | CCMP | Counter Mode/CBC-MAC Protocol | 17 | supplemental | 1.4-C14 |
| ACR-032 | CCTV | Closed-circuit Television | 17 | mapped | 1.2-C24 |
| ACR-033 | CERT | Computer Emergency Response Team | 17 | supplemental | 4.8-C01 |
| ACR-034 | CFB | Cipher Feedback | 17 | supplemental | 1.4-C14 |
| ACR-035 | CHAP | Challenge Handshake Authentication Protocol | 17 | supplemental | 4.1-C27 |
| ACR-036 | CIA | Confidentiality, Integrity, Availability | 17 | mapped | 1.2-C01, 1.2-C02, 1.2-C03 |
| ACR-037 | CIO | Chief Information Officer | 17 | unresolved | Unassigned |
| ACR-038 | CIRT | Computer Incident Response Team | 17 | supplemental | 4.8-C01 |
| ACR-039 | CMS | Content Management System | 17 | unresolved | Unassigned |
| ACR-040 | COOP | Continuity of Operation Planning | 17 | mapped | 3.4-C05 |
| ACR-041 | COPE | Corporate Owned, Personally Enabled | 17 | mapped | 4.1-C19 |
| ACR-042 | CP | Contingency Planning | 17 | supplemental | 3.4-C05 |
| ACR-043 | CRC | Cyclical Redundancy Check | 17 | supplemental | 1.4-C23 |
| ACR-044 | CRL | Certificate Revocation List | 17 | mapped | 1.4-C30 |
| ACR-045 | CSO | Chief Security Officer | 17 | unresolved | Unassigned |
| ACR-046 | CSP | Cloud Service Provider | 17 | supplemental | 3.1-C01 |
| ACR-047 | CSR | Certificate Signing Request | 17 | mapped | 1.4-C35 |
| ACR-048 | CSRF | Cross-site Request Forgery | 17 | supplemental | 2.4-C25 |
| ACR-049 | CSU | Channel Service Unit | 17 | supplemental | 3.2-C04 |
| ACR-050 | CTM | Counter Mode | 17 | ambiguous | Unassigned |
| ACR-051 | CTO | Chief Technology Officer | 17 | unresolved | Unassigned |
| ACR-052 | CVE | Common Vulnerability Enumeration | 17 | ambiguous | 4.3-C18 |
| ACR-053 | CVSS | Common Vulnerability Scoring System | 17 | mapped | 4.3-C17 |
| ACR-054 | CYOD | Choose Your Own Device | 17 | mapped | 4.1-C20 |
| ACR-055 | DAC | Discretionary Access Control | 17 | mapped | 4.6-C12 |
| ACR-056 | DBA | Database Administrator | 17 | supplemental | 5.1-C30 |
| ACR-057 | DDoS | Distributed Denial of Service | 17 | mapped | 2.4-C13, 2.4-C14, 2.4-C15 |
| ACR-058 | DEP | Data Execution Prevention | 17 | supplemental | 2.3-C02 |
| ACR-059 | DES | Digital Encryption Standard | 17 | supplemental | 1.4-C14 |
| ACR-060 | DHCP | Dynamic Host Configuration Protocol | 17 | supplemental | 3.2-C04 |
| ACR-061 | DHE | Diffie-Hellman Ephemeral | 17 | mapped | 1.4-C13 |
| ACR-062 | DKIM | DomainKeys Identified Mail | 17 | mapped | 4.5-C21 |
| ACR-063 | DLL | Dynamic Link Library | 17 | supplemental | 2.3-C01 |
| ACR-064 | DLP | Data Loss Prevention | 17 | mapped | 4.5-C25, 4.4-C17 |
| ACR-065 | DMARC | Domain Message Authentication Reporting and Conformance | 17 | ambiguous | 4.5-C20 |
| ACR-066 | DNAT | Destination Network Address Translation | 17 | supplemental | 3.2-C04 |
| ACR-067 | DNS | Domain Name System | 17 | mapped | 2.4-C16, 4.5-C19 |
| ACR-068 | DoS | Denial of Service | 17 | supplemental | 2.4-C13 |
| ACR-069 | DPO | Data Privacy Officer | 17 | supplemental | 5.4-C12, 5.4-C21 |
| ACR-070 | DRP | Disaster Recovery Plan | 18 | mapped | 5.1-C06 |
| ACR-071 | DSA | Digital Signature Algorithm | 18 | supplemental | 1.4-C25 |
| ACR-072 | DSL | Digital Subscriber Line | 18 | supplemental | 3.2-C04 |
| ACR-073 | EAP | Extensible Authentication Protocol | 18 | mapped | 3.2-C17 |
| ACR-074 | ECB | Electronic Code Book | 18 | supplemental | 1.4-C14 |
| ACR-075 | ECC | Elliptic Curve Cryptography | 18 | mapped | 1.4-C12 |
| ACR-076 | ECDHE | Elliptic Curve Diffie-Hellman Ephemeral | 18 | mapped | 1.4-C13 |
| ACR-077 | ECDSA | Elliptic Curve Digital Signature Algorithm | 18 | supplemental | 1.4-C25 |
| ACR-078 | EDR | Endpoint Detection and Response | 18 | mapped | 4.5-C27 |
| ACR-079 | EFS | Encrypted File System | 18 | mapped | 1.4-C06 |
| ACR-080 | ERP | Enterprise Resource Planning | 18 | unresolved | Unassigned |
| ACR-081 | ESN | Electronic Serial Number | 18 | supplemental | 4.1-C21 |
| ACR-082 | ESP | Encapsulated Security Payload | 18 | supplemental | 3.2-C26 |
| ACR-083 | FACL | File System Access Control List | 18 | supplemental | 2.5-C12 |
| ACR-084 | FDE | Full Disk Encryption | 18 | mapped | 1.4-C04 |
| ACR-085 | FIM | File Integrity Management | 18 | ambiguous | 4.5-C24 |
| ACR-086 | FPGA | Field Programmable Gate Array | 18 | supplemental | 3.1-C12 |
| ACR-087 | FRR | False Rejection Rate | 18 | supplemental | 4.6-C18 |
| ACR-088 | FTP | File Transfer Protocol | 18 | supplemental | 4.5-C16 |
| ACR-089 | FTPS | Secured File Transfer Protocol | 18 | ambiguous | 4.5-C16 |
| ACR-090 | GCM | Galois Counter Mode | 18 | supplemental | 1.4-C14 |
| ACR-091 | GDPR | General Data Protection Regulation | 18 | supplemental | 5.4-C12 |
| ACR-092 | GPG | Gnu Privacy Guard | 18 | supplemental | 4.5-C23 |
| ACR-093 | GPO | Group Policy Object | 18 | mapped | 4.5-C14 |
| ACR-094 | GPS | Global Positioning System | 18 | supplemental | 4.6-C24 |
| ACR-095 | GPU | Graphics Processing Unit | 18 | supplemental | 3.1-C32 |
| ACR-096 | GRE | Generic Routing Encapsulation | 18 | supplemental | 3.2-C24 |
| ACR-097 | HA | High Availability | 18 | mapped | 3.1-C13, 3.4-C25 |
| ACR-098 | HDD | Hard Disk Drive | 18 | supplemental | 1.4-C04 |
| ACR-099 | HIDS | Host-based Intrusion Detection System | 18 | supplemental | 3.2-C13 |
| ACR-100 | HIPS | Host-based Intrusion Prevention System | 18 | mapped | 2.5-C16 |
| ACR-101 | HMAC | Hashed Message Authentication Code | 18 | supplemental | 1.4-C23 |
| ACR-102 | HOTP | HMAC-based One-time Password | 18 | supplemental | 4.6-C19 |
| ACR-103 | HSM | Hardware Security Module | 18 | mapped | 1.4-C17 |
| ACR-104 | HTML | Hypertext Markup Language | 18 | supplemental | 2.3-C10 |
| ACR-105 | HTTP | Hypertext Transfer Protocol | 18 | supplemental | 4.5-C01 |
| ACR-106 | HTTPS | Hypertext Transfer Protocol Secure | 18 | mapped | 4.5-C01 |
| ACR-107 | HVAC | Heating, Ventilation Air Conditioning | 18 | supplemental | 2.4-C12 |
| ACR-108 | IaaS | Infrastructure as a Service | 18 | supplemental | 3.1-C01 |
| ACR-109 | IaC | Infrastructure as Code | 18 | mapped | 3.1-C02 |
| ACR-110 | IAM | Identity and Access Management | 18 | mapped | 4.6-C01 |
| ACR-111 | ICMP | Internet Control Message Protocol | 18 | supplemental | 2.4-C18 |
| ACR-112 | ICS | Industrial Control Systems | 18 | mapped | 3.1-C10, 4.1-C11 |
| ACR-113 | IDEA | International Data Encryption Algorithm | 18 | supplemental | 1.4-C14 |
| ACR-114 | IDF | Intermediate Distribution Frame | 18 | supplemental | 3.2-C04 |
| ACR-115 | IdP | Identity Provider | 18 | mapped | 4.6-C04 |
| ACR-116 | IDS | Intrusion Detection System | 18 | mapped | 3.2-C13, 4.5-C30, 4.9-C05 |
| ACR-117 | IEEE | Institute of Electrical and Electronics Engineers | 18 | supplemental | 3.2-C16, 4.1-C22 |
| ACR-118 | IKE | Internet Key Exchange | 18 | supplemental | 3.2-C26 |
| ACR-119 | IM | Instant Messaging | 18 | mapped | 2.2-C03 |
| ACR-120 | IMAP | Internet Message Access Protocol | 18 | supplemental | 4.5-C16 |
| ACR-121 | IoC | Indicators of Compromise | 18 | supplemental | 4.8-C12 |
| ACR-122 | IoT | Internet of Things | 18 | mapped | 3.1-C09, 4.1-C14 |
| ACR-123 | IP | Internet Protocol | 18 | supplemental | 3.2-C04 |
| ACR-124 | IPS | Intrusion Prevention System | 18 | mapped | 3.2-C13, 4.5-C30, 4.9-C05 |
| ACR-125 | IPSec | Internet Protocol Security | 18 | mapped | 3.2-C26 |
| ACR-126 | IR | Incident Response | 18 | mapped | 4.8-C01, 4.8-C19, 5.1-C07 |
| ACR-127 | IRC | Internet Relay Chat | 18 | supplemental | 2.2-C03 |
| ACR-128 | IRP | Incident Response Plan | 18 | mapped | 4.8-C01 |
| ACR-129 | ISO | International Standards Organization | 18 | ambiguous | Unassigned |
| ACR-130 | ISP | Internet Service Provider | 18 | supplemental | 3.2-C04, 2.3-C16 |
| ACR-131 | ISSO | Information Systems Security Officer | 18 | unresolved | Unassigned |
| ACR-132 | IV | Initialization Vector | 18 | supplemental | 1.4-C11 |
| ACR-133 | KDC | Key Distribution Center | 18 | supplemental | 4.1-C27 |
| ACR-134 | KEK | Key Encryption Key | 18 | supplemental | 1.4-C18 |
| ACR-135 | L2TP | Layer 2 Tunneling Protocol | 18 | supplemental | 3.2-C24 |
| ACR-136 | LAN | Local Area Network | 18 | supplemental | 3.2-C04 |
| ACR-137 | LDAP | Lightweight Directory Access Protocol | 18 | mapped | 4.6-C08 |
| ACR-138 | LEAP | Lightweight Extensible Authentication Protocol | 18 | supplemental | 4.1-C27 |
| ACR-139 | MaaS | Monitoring as a Service | 18 | supplemental | 4.4-C03 |
| ACR-140 | MAC | Mandatory Access Control | 18 | ambiguous | 4.6-C11 |
| ACR-141 | MAC | Media Access Control | 18 | ambiguous | 3.2-C16 |
| ACR-142 | MAC | Message Authentication Code | 18 | ambiguous | 1.4-C23 |
| ACR-143 | MAN | Metropolitan Area Network | 18 | supplemental | 3.2-C04 |
| ACR-144 | MBR | Master Boot Record | 18 | supplemental | 2.4-C09 |
| ACR-145 | MD5 | Message Digest 5 | 18 | supplemental | 1.4-C23 |
| ACR-146 | MDF | Main Distribution Frame | 18 | supplemental | 3.2-C04 |
| ACR-147 | MDM | Mobile Device Management | 18 | mapped | 4.1-C17 |
| ACR-148 | MFA | Multifactor Authentication | 18 | mapped | 4.6-C21, 4.6-C22, 4.6-C23, 4.6-C24, 4.6-C35 |
| ACR-149 | MFD | Multifunction Device | 18 | supplemental | 4.2-C04 |
| ACR-150 | MFP | Multifunction Printer | 18 | supplemental | 4.2-C04 |
| ACR-151 | ML | Machine Learning | 18 | unresolved | Unassigned |
| ACR-152 | MMS | Multimedia Message Service | 18 | supplemental | 2.2-C03 |
| ACR-153 | MOA | Memorandum of Agreement | 18 | mapped | 5.3-C09 |
| ACR-154 | MOU | Memorandum of Understanding | 18 | mapped | 5.3-C10 |
| ACR-155 | MPLS | Multi-protocol Label Switching | 18 | supplemental | 3.2-C04 |
| ACR-156 | MSA | Master Service Agreement | 18 | mapped | 5.3-C11 |
| ACR-157 | MSCHAP | Microsoft Challenge Handshake Authentication Protocol | 18 | supplemental | 4.1-C27 |
| ACR-158 | MSP | Managed Service Provider | 18 | mapped | 2.2-C16 |
| ACR-159 | MSSP | Managed Security Service Provider | 18 | supplemental | 2.2-C16 |
| ACR-160 | MTBF | Mean Time Between Failures | 18 | mapped | 5.2-C33 |
| ACR-161 | MTTF | Mean Time to Failure | 18 | supplemental | 3.4-C01, 5.2-C33 |
| ACR-162 | MTTR | Mean Time to Recover | 19 | ambiguous | 5.2-C32 |
| ACR-163 | MTU | Maximum Transmission Unit | 19 | unresolved | Unassigned |
| ACR-164 | NAC | Network Access Control | 19 | mapped | 4.5-C26 |
| ACR-165 | NAT | Network Address Translation | 19 | supplemental | 3.2-C04 |
| ACR-166 | NDA | Non-disclosure Agreement | 19 | mapped | 5.3-C13 |
| ACR-167 | NFC | Near Field Communication | 19 | supplemental | 1.2-C26 |
| ACR-168 | NGFW | Next-generation Firewall | 19 | mapped | 3.2-C20 |
| ACR-169 | NIDS | Network-based Intrusion Detection System | 19 | supplemental | 3.2-C13 |
| ACR-170 | NIPS | Network-based Intrusion Prevention System | 19 | supplemental | 3.2-C13 |
| ACR-171 | NIST | National Institute of Standards & Technology | 19 | supplemental | 4.4-C13 |
| ACR-172 | NTFS | New Technology File System | 19 | supplemental | 2.5-C12 |
| ACR-173 | NTLM | New Technology LAN Manager | 19 | supplemental | 4.1-C27 |
| ACR-174 | NTP | Network Time Protocol | 19 | supplemental | 3.2-C04 |
| ACR-175 | OAUTH | Open Authorization | 19 | mapped | 4.6-C09 |
| ACR-176 | OCSP | Online Certificate Status Protocol | 19 | mapped | 1.4-C31 |
| ACR-177 | OID | Object Identifier | 19 | supplemental | 1.4-C37 |
| ACR-178 | OS | Operating System | 19 | mapped | 2.3-C07 |
| ACR-179 | OSINT | Open-source Intelligence | 19 | mapped | 4.3-C05 |
| ACR-180 | OSPF | Open Shortest Path First | 19 | supplemental | 4.1-C08 |
| ACR-181 | OT | Operational Technology | 19 | mapped | 3.1-C10 |
| ACR-182 | OTA | Over the Air | 19 | supplemental | 2.3-C11 |
| ACR-183 | OVAL | Open Vulnerability Assessment Language | 19 | supplemental | 4.4-C12 |
| ACR-184 | P12 | PKCS #12 | 19 | supplemental | 1.4-C37 |
| ACR-185 | P2P | Peer to Peer | 19 | supplemental | 3.1-C06 |
| ACR-186 | PaaS | Platform as a Service | 19 | supplemental | 3.1-C01 |
| ACR-187 | PAC | Proxy Auto Configuration | 19 | supplemental | 4.5-C09 |
| ACR-188 | PAM | Privileged Access Management | 19 | ambiguous | 4.6-C32, 4.6-C33, 4.6-C34, 4.6-C36 |
| ACR-189 | PAM | Pluggable Authentication Modules | 19 | ambiguous | 4.1-C27 |
| ACR-190 | PAP | Password Authentication Protocol | 19 | supplemental | 4.1-C27 |
| ACR-191 | PAT | Port Address Translation | 19 | supplemental | 3.2-C04 |
| ACR-192 | PBKDF2 | Password-based Key Derivation Function 2 | 19 | mapped | 1.4-C26 |
| ACR-193 | PBX | Private Branch Exchange | 19 | unresolved | Unassigned |
| ACR-194 | PCAP | Packet Capture | 19 | mapped | 4.9-C11 |
| ACR-195 | PCI DSS | Payment Card Industry Data Security Standard | 19 | supplemental | 3.3-C01 |
| ACR-196 | PDU | Power Distribution Unit | 19 | supplemental | 3.1-C31 |
| ACR-197 | PEAP | Protected Extensible Authentication Protocol | 19 | supplemental | 4.1-C27 |
| ACR-198 | PED | Personal Electronic Device | 19 | supplemental | 4.1-C18 |
| ACR-199 | PEM | Privacy Enhanced Mail | 19 | supplemental | 1.4-C37 |
| ACR-200 | PFS | Perfect Forward Secrecy | 19 | mapped | 1.4-C13 |
| ACR-201 | PGP | Pretty Good Privacy | 19 | supplemental | 4.5-C23 |
| ACR-202 | PHI | Personal Health Information | 19 | supplemental | 3.3-C01 |
| ACR-203 | PII | Personally Identifiable Information | 19 | supplemental | 3.3-C01 |
| ACR-204 | PIV | Personal Identity Verification | 19 | supplemental | 1.2-C26 |
| ACR-205 | PKCS | Public Key Cryptography Standards | 19 | supplemental | 1.4-C37 |
| ACR-206 | PKI | Public Key Infrastructure | 19 | mapped | 1.4-C01, 1.4-C02, 1.4-C03, 1.4-C40 |
| ACR-207 | POP | Post Office Protocol | 19 | supplemental | 4.5-C16 |
| ACR-208 | POTS | Plain Old Telephone Service | 19 | supplemental | 3.2-C04 |
| ACR-209 | PPP | Point-to-Point Protocol | 19 | supplemental | 4.1-C27 |
| ACR-210 | PPTP | Point-to-Point Tunneling Protocol | 19 | supplemental | 3.2-C24 |
| ACR-211 | PSK | Pre-shared Key | 19 | supplemental | 1.4-C11 |
| ACR-212 | PTZ | Pan-tilt-zoom | 19 | supplemental | 1.2-C24 |
| ACR-213 | PUP | Potentially Unwanted Program | 19 | supplemental | 2.4-C05 |
| ACR-214 | RA | Recovery Agent | 19 | ambiguous | 1.4-C03 |
| ACR-215 | RA | Registration Authority | 19 | ambiguous | 1.4-C29 |
| ACR-216 | RACE | Research and Development in Advanced Communications Technologies in Europe | 19 | supplemental | 1.4-C23 |
| ACR-217 | RAD | Rapid Application Development | 19 | supplemental | 5.1-C08 |
| ACR-218 | RADIUS | Remote Authentication Dial-in User Service | 19 | mapped | 4.1-C25 |
| ACR-219 | RAID | Redundant Array of Inexpensive Disks | 19 | supplemental | 3.4-C20 |
| ACR-220 | RAS | Remote Access Server | 19 | supplemental | 3.2-C23 |
| ACR-221 | RAT | Remote Access Trojan | 19 | supplemental | 2.4-C02 |
| ACR-222 | RBAC | Role-based Access Control | 19 | ambiguous | 4.6-C13 |
| ACR-223 | RBAC | Rule-based Access Control | 19 | ambiguous | 4.6-C14 |
| ACR-224 | RC4 | Rivest Cipher version 4 | 19 | supplemental | 1.4-C14 |
| ACR-225 | RDP | Remote Desktop Protocol | 19 | supplemental | 3.2-C23 |
| ACR-226 | RFID | Radio Frequency Identifier | 19 | ambiguous | 2.4-C11 |
| ACR-227 | RIPEMD | RACE Integrity Primitives Evaluation Message Digest | 19 | supplemental | 1.4-C23 |
| ACR-228 | ROI | Return on Investment | 19 | supplemental | 3.1-C23 |
| ACR-229 | RPO | Recovery Point Objective | 19 | mapped | 5.2-C31 |
| ACR-230 | RSA | Rivest, Shamir, & Adleman | 19 | mapped | 1.4-C12 |
| ACR-231 | RTBH | Remotely Triggered Black Hole | 19 | supplemental | 2.4-C13 |
| ACR-232 | RTO | Recovery Time Objective | 19 | mapped | 5.2-C30 |
| ACR-233 | RTOS | Real-time Operating System | 19 | mapped | 3.1-C11, 4.1-C13 |
| ACR-234 | RTP | Real-time Transport Protocol | 19 | supplemental | 3.2-C04 |
| ACR-235 | S/MIME | Secure/Multipurpose Internet Mail Extensions | 19 | supplemental | 1.4-C11, 1.4-C25 |
| ACR-236 | SaaS | Software as a Service | 19 | supplemental | 3.1-C01 |
| ACR-237 | SAE | Simultaneous Authentication of Equals | 19 | supplemental | 4.1-C26 |
| ACR-238 | SAML | Security Assertions Markup Language | 19 | mapped | 4.6-C10 |
| ACR-239 | SAN | Storage Area Network | 19 | ambiguous | 3.4-C11 |
| ACR-240 | SAN | Subject Alternative Name | 19 | ambiguous | 1.4-C36 |
| ACR-241 | SASE | Secure Access Service Edge | 19 | mapped | 3.2-C28 |
| ACR-242 | SCADA | Supervisory Control and Data Acquisition | 19 | mapped | 3.1-C10, 4.1-C11 |
| ACR-243 | SCAP | Security Content Automation Protocol | 19 | mapped | 4.4-C12 |
| ACR-244 | SCEP | Simple Certificate Enrollment Protocol | 19 | supplemental | 1.4-C35 |
| ACR-245 | SD-WAN | Software-defined Wide Area Network | 19 | mapped | 3.2-C27 |
| ACR-246 | SDK | Software Development Kit | 19 | supplemental | 5.1-C08 |
| ACR-247 | SDLC | Software Development Lifecycle | 19 | mapped | 5.1-C08 |
| ACR-248 | SDLM | Software Development Lifecycle Methodology | 19 | supplemental | 5.1-C08 |
| ACR-249 | SDN | Software-defined Networking | 20 | mapped | 3.1-C20 |
| ACR-250 | SE Linux | Security-enhanced Linux | 20 | mapped | 4.5-C15 |
| ACR-251 | SED | Self-encrypting Drives | 20 | supplemental | 1.4-C04 |
| ACR-252 | SEH | Structured Exception Handler | 20 | supplemental | 2.3-C02 |
| ACR-253 | SFTP | Secured File Transfer Protocol | 20 | ambiguous | 4.5-C16 |
| ACR-254 | SHA | Secure Hashing Algorithm | 20 | ambiguous | 1.4-C23 |
| ACR-255 | SHTTP | Secure Hypertext Transfer Protocol | 20 | unresolved | Unassigned |
| ACR-256 | SIEM | Security Information and Event Management | 20 | mapped | 4.4-C15 |
| ACR-257 | SIM | Subscriber Identity Module | 20 | supplemental | 4.1-C21 |
| ACR-258 | SLA | Service-level Agreement | 20 | mapped | 5.3-C08 |
| ACR-259 | SLE | Single Loss Expectancy | 20 | mapped | 5.2-C11 |
| ACR-260 | SMS | Short Message Service | 20 | mapped | 2.2-C02 |
| ACR-261 | SMTP | Simple Mail Transfer Protocol | 20 | supplemental | 4.5-C16 |
| ACR-262 | SMTPS | Simple Mail Transfer Protocol Secure | 20 | supplemental | 4.5-C16 |
| ACR-263 | SNMP | Simple Network Management Protocol | 20 | mapped | 4.4-C18 |
| ACR-264 | SOAP | Simple Object Access Protocol | 20 | supplemental | 4.7-C09 |
| ACR-265 | SOAR | Security Orchestration, Automation, Response | 20 | supplemental | 4.7-C09 |
| ACR-266 | SoC | System on Chip | 20 | supplemental | 3.1-C12 |
| ACR-267 | SOC | Security Operations Center | 20 | supplemental | 4.8-C02 |
| ACR-268 | SOW | Statement of Work | 20 | mapped | 5.3-C12 |
| ACR-269 | SPF | Sender Policy Framework | 20 | mapped | 4.5-C22 |
| ACR-270 | SPIM | Spam over Internet Messaging | 20 | supplemental | 2.2-C03 |
| ACR-271 | SQL | Structured Query Language | 20 | mapped | 2.3-C09 |
| ACR-272 | SQLi | SQL Injection | 20 | mapped | 2.3-C09 |
| ACR-273 | SRTP | Secure Real-Time Protocol | 20 | supplemental | 4.5-C16 |
| ACR-274 | SSD | Solid State Drive | 20 | supplemental | 1.4-C04 |
| ACR-275 | SSH | Secure Shell | 20 | supplemental | 4.5-C16 |
| ACR-276 | SSL | Secure Sockets Layer | 20 | supplemental | 3.2-C25 |
| ACR-277 | SSO | Single Sign-on | 20 | mapped | 4.6-C05 |
| ACR-278 | STIX | Structured Threat Information eXchange | 20 | supplemental | 4.3-C07 |
| ACR-279 | SWG | Secure Web Gateway | 20 | supplemental | 3.2-C28 |
| ACR-280 | TACACS+ | Terminal Access Controller Access Control System | 20 | supplemental | 4.1-C25 |
| ACR-281 | TAXII | Trusted Automated eXchange of Indicator Information | 20 | supplemental | 4.3-C07 |
| ACR-282 | TCP/IP | Transmission Control Protocol/Internet Protocol | 20 | supplemental | 3.2-C04 |
| ACR-283 | TGT | Ticket Granting Ticket | 20 | supplemental | 4.1-C27 |
| ACR-284 | TKIP | Temporal Key Integrity Protocol | 20 | supplemental | 4.1-C26 |
| ACR-285 | TLS | Transport Layer Security | 20 | mapped | 3.2-C25 |
| ACR-286 | TOC | Time-of-check | 20 | mapped | 2.3-C04 |
| ACR-287 | TOTP | Time-based One-time Password | 20 | supplemental | 4.6-C19 |
| ACR-288 | TOU | Time-of-use | 20 | mapped | 2.3-C05 |
| ACR-289 | TPM | Trusted Platform Module | 20 | mapped | 1.4-C16 |
| ACR-290 | TTP | Tactics, Techniques, and Procedures | 20 | supplemental | 4.8-C12 |
| ACR-291 | TSIG | Transaction Signature | 20 | supplemental | 2.4-C16 |
| ACR-292 | UAT | User Acceptance Testing | 20 | supplemental | 1.3-C05 |
| ACR-293 | UAV | Unmanned Aerial Vehicle | 20 | unresolved | Unassigned |
| ACR-294 | UDP | User Datagram Protocol | 20 | supplemental | 3.2-C04 |
| ACR-295 | UEFI | Unified Extensible Firmware Interface | 20 | supplemental | 2.3-C11 |
| ACR-296 | UEM | Unified Endpoint Management | 20 | supplemental | 4.1-C17 |
| ACR-297 | UPS | Uninterruptable Power Supply | 20 | mapped | 3.4-C24 |
| ACR-298 | URI | Uniform Resource Identifier | 20 | supplemental | 4.5-C10 |
| ACR-299 | URL | Universal Resource Locator | 20 | ambiguous | 4.5-C10 |
| ACR-300 | USB | Universal Serial Bus | 20 | supplemental | 2.2-C07 |
| ACR-301 | USB OTG | USB On the Go | 20 | supplemental | 2.2-C07 |
| ACR-302 | UTM | Unified Threat Management | 20 | mapped | 3.2-C19 |
| ACR-303 | UTP | Unshielded Twisted Pair | 20 | supplemental | 3.2-C04 |
| ACR-304 | VBA | Visual Basic | 20 | supplemental | 2.2-C05 |
| ACR-305 | VDE | Virtual Desktop Environment | 20 | supplemental | 3.1-C08 |
| ACR-306 | VDI | Virtual Desktop Infrastructure | 20 | supplemental | 3.1-C08 |
| ACR-307 | VLAN | Virtual Local Area Network | 20 | mapped | 3.1-C19 |
| ACR-308 | VLSM | Variable Length Subnet Masking | 20 | supplemental | 3.1-C19 |
| ACR-309 | VM | Virtual Machine | 20 | mapped | 3.1-C08, 2.3-C14 |
| ACR-310 | VoIP | Voice over IP | 20 | supplemental | 3.2-C04 |
| ACR-311 | VPC | Virtual Private Cloud | 20 | supplemental | 3.1-C01 |
| ACR-312 | VPN | Virtual Private Network | 20 | mapped | 3.2-C22 |
| ACR-313 | VTC | Video Teleconferencing | 20 | supplemental | 3.2-C04 |
| ACR-314 | WAF | Web Application Firewall | 20 | mapped | 3.2-C18 |
| ACR-315 | WAP | Wireless Access Point | 20 | mapped | 4.1-C15 |
| ACR-316 | WEP | Wired Equivalent Privacy | 20 | supplemental | 4.1-C26 |
| ACR-317 | WIDS | Wireless Intrusion Detection System | 20 | supplemental | 3.2-C13 |
| ACR-318 | WIPS | Wireless Intrusion Prevention System | 20 | supplemental | 3.2-C13 |
| ACR-319 | WO | Work Order | 20 | mapped | 5.3-C12 |
| ACR-320 | WPA | Wi-Fi Protected Access | 20 | mapped | 4.1-C24 |
| ACR-321 | WPS | Wi-Fi Protected Setup | 20 | supplemental | 4.1-C26 |
| ACR-322 | WTLS | Wireless TLS | 20 | supplemental | 4.1-C26 |
| ACR-323 | XDR | Extended Detection and Response | 20 | mapped | 4.5-C27 |
| ACR-324 | XML | Extensible Markup Language | 20 | supplemental | 4.7-C09 |
| ACR-325 | XOR | Exclusive Or | 20 | supplemental | 1.4-C14 |
| ACR-326 | XSRF | Cross-site Request Forgery | 20 | supplemental | 2.4-C25 |
| ACR-327 | XSS | Cross-site Scripting | 20 | mapped | 2.3-C10 |
