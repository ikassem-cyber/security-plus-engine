Snapshot: **`snap-advw-20261112`**. Reviewed all 100 items in the supplied sample; its SHA-256 matches the manifest entry. No files were modified, and `data/user/` was not accessed. This is an advisory spot-check, not formal mastery verification.

“None” means no substantive problem identified across the five requested checks.

| id | key verdict | issues |
|---|---|---|
| Q0217 | CORRECT | none |
| Q0268 | CORRECT | none |
| Q0292 | CORRECT | none |
| Q0420 | CORRECT | none |
| Q0422 | CORRECT | none |
| Q0456 | CORRECT | none |
| Q0553 | CORRECT | none |
| Q0649 | CORRECT | none |
| Q0672 | CORRECT | none |
| Q0792 | CORRECT | none |
| Q0968 | CORRECT | none |
| Q0984 | CORRECT | none |
| Q1146 | CORRECT | none |
| Q1215 | CORRECT | none |
| Q1275 | CORRECT | none |
| Q1333 | CORRECT | none |
| Q1401 | CORRECT | none |
| Q1403 | CORRECT | none |
| Q1682 | CORRECT | none |
| Q1712 | CORRECT | none |
| Q1768 | CORRECT | none |
| Q1822 | CORRECT | none |
| Q1842 | CORRECT | none |
| Q1883 | CORRECT | ADVC-01: wrong cloud distractor reason |
| Q2022 | CORRECT | none |
| Q2063 | CORRECT | none |
| Q2148 | CORRECT | none |
| Q2185 | CORRECT | none |
| Q2220 | CORRECT | none |
| Q2263 | CORRECT | none |
| Q2290 | CORRECT | none |
| Q2369 | CORRECT | none |
| Q2440 | CORRECT | none |
| Q2509 | CORRECT | none |
| Q2646 | CORRECT | none |
| Q2659 | CORRECT | none |
| Q2671 | CORRECT | none |
| Q2716 | CORRECT | none |
| Q2794 | CORRECT | none |
| Q2831 | CORRECT | none |
| Q2837 | CORRECT | none |
| Q2840 | CORRECT | none |
| Q2909 | CORRECT | none |
| Q2957 | CORRECT | none |
| Q3000 | CORRECT | none |
| Q3040 | CORRECT | none |
| Q3047 | CORRECT | none |
| Q3114 | CORRECT | none |
| Q3137 | CORRECT | none |
| Q3159 | CORRECT | none |
| Q3163 | CORRECT | none |
| Q3274 | CORRECT | none |
| Q3471 | CORRECT | none |
| Q3476 | CORRECT | none |
| Q3477 | CORRECT | none |
| Q3568 | CORRECT | ADVC-02: wrong generator distractor reason |
| Q3832 | CORRECT | none |
| Q3842 | CORRECT | none |
| Q4041 | CORRECT | none |
| Q4057 | CORRECT | none |
| Q4113 | CORRECT | none |
| Q4216 | CORRECT | none |
| Q4345 | CORRECT | none |
| Q4416 | CORRECT | none |
| Q4522 | CORRECT | none |
| Q4557 | CORRECT | ADVC-03: TCP 389 incorrectly treated as necessarily unencrypted |
| Q4648 | CORRECT | none |
| Q4716 | CORRECT | none |
| Q4804 | CORRECT | none |
| Q4816 | CORRECT | none |
| Q4820 | CORRECT | none |
| Q4919 | CORRECT | none |
| Q5205 | CORRECT | none |
| Q5252 | CORRECT | none |
| Q5503 | CORRECT | none |
| Q5841 | CORRECT | none |
| Q6010 | CORRECT | none |
| Q6042 | CORRECT | none |
| Q6143 | CORRECT | none |
| Q6145 | CORRECT | none |
| Q6233 | CORRECT | none |
| Q6315 | CORRECT | none |
| Q6316 | CORRECT | ADVC-04: false statement about bypassing SCIM |
| Q6411 | CORRECT | none |
| Q6514 | DEBATABLE — option 1 defensible | ADVC-05: unsupported guest-to-host inference |
| Q6523 | CORRECT | none |
| Q6540 | CORRECT | none |
| Q6612 | CORRECT | none |
| Q6803 | CORRECT | none |
| Q6816 | CORRECT | none |
| Q6827 | CORRECT | none |
| Q6841 | CORRECT | none |
| Q6849 | CORRECT | none |
| Q6908 | CORRECT | none |
| Q6916 | CORRECT | none |
| Q7000 | CORRECT | none |
| Q7007 | CORRECT | none |
| Q7020 | CORRECT | none |
| Q7049 | CORRECT | none |
| Q7170 | CORRECT | none |

**ADVC-01 — medium — OPEN: Q1883: Cloud does not necessarily mean renting from a provider**

Evidence: Option 1’s reason states, “Cloud rents resources from a provider.” Private cloud can be owned and operated by the organization on its own premises. [NIST SP 800-145](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-145.pdf) explicitly permits this.

Suggested correction: “The scenario establishes on-premises hosting; it does not establish cloud characteristics such as on-demand provisioning and resource pooling.” Retain option 2 as the best answer.

**ADVC-02 — medium — OPEN: Q3568: Office generators can support remote users**

Evidence: Option 4’s reason says generators for an unused building “do not support remote users.” An unoccupied office could still house VPN gateways, identity services, servers and network equipment needed by remote staff. The stem does not rule this out.

Suggested correction: “Generator fuel is a facility/power capacity consideration, whereas the question asks specifically about technology capacity for 2,000 remote users.” Retain option 2.

**ADVC-03 — medium — OPEN: Q4557: Port 389 can carry TLS-protected LDAP**

Evidence: Option 1’s reason says “389 remains an unencrypted path”; the keyed rationale similarly treats the port number as establishing cleartext operation. LDAP on TCP 389 can be upgraded to TLS using StartTLS. Microsoft documents both implicit TLS on 636 and StartTLS on 389. [Microsoft AD protocol specification](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-adts/8e73932f-70cf-46d6-88b1-8d9f86235e81)

Suggested correction: Specify that the existing 389 listener permits unencrypted LDAP without requiring StartTLS. Explain that closing this unused listener removes that cleartext path and reduces exposed services. Retain option 2.

**ADVC-04 — high — OPEN: Q6316: Local passwords do not inherently bypass SCIM deactivation**

Evidence: The overall explanation ends, “local passwords bypass both,” referring to SAML and SCIM. Local authentication can bypass SAML, but SCIM manages the application account itself. Properly applied account deactivation should prevent local login to that account too. SCIM’s `active` attribute represents administrative status; implementations commonly suspend login when it becomes false. [RFC 7643 §4.1.1](https://www.rfc-editor.org/rfc/rfc7643.html#section-4.1.1), [Microsoft provisioning documentation](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/how-provisioning-works#deprovisioning)

Suggested correction: “Local passwords bypass SAML sign-in restrictions. Configure SCIM deactivation to disable the mapped SaaS account, verify that all its authentication paths are denied, and disable unnecessary local sign-in.” Retain option 2.

**ADVC-05 — high — OPEN: Q6514: CVSS scope change does not establish a guest-to-host exploit path**

Evidence: Option 3 and its explanation infer that the contractors’ guest-shell accounts satisfy the hypervisor flaw’s prerequisites and that `S:C` establishes impact from guest to host and other VMs.

`AV:L` identifies local exploitation requirements; `PR:L` describes required privileges; `S:C` means impact crosses a security authority boundary. These fields alone do not identify the necessary account’s location or the particular boundary crossed. [FIRST CVSS v3.1 specification, §§2.1–2.2](https://www.first.org/cvss/v3.1/specification-document)

The intended guest-escape interpretation is plausible, but not established. If A instead requires host-local privileges unavailable to contractors, option 1 is defensible. I therefore judge the key **DEBATABLE**, rather than definitely wrong.

Suggested correction: Add that A is exploitable by an unprivileged guest process and permits host compromise affecting other VMs. Then retain option 3, explaining that the vulnerability description establishes the path and the vector summarizes its characteristics.

Counts: **100 reviewed; 99 CORRECT, 1 DEBATABLE, 0 WRONG.** Five findings affect five items: **2 high, 3 medium, 0 low**; 95 items have no reported issue. No material answer cues or clear objective-fit mismatches identified.

**Overall verdict: FAIL**