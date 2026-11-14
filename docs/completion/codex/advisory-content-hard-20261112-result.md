Snapshot: **snap-advh-20261112**. Reviewed all 100 items; the input hash matches its manifest entry. No files modified; `data/user/` was not read. This is an advisory spot-check, **not a formal mastery audit or verification**.

“None” means no substantive issue found across the five requested checks.

| id | key verdict | issues |
|---|---|---|
| Q0294 | CORRECT | none |
| Q2222 | CORRECT | none |
| Q2319 | CORRECT | none |
| Q2359 | CORRECT | none |
| Q2376 | CORRECT | none |
| Q2380 | CORRECT | none |
| Q2388 | CORRECT | none |
| Q2425 | CORRECT | ADVC-01: explanation overstates segmentation protection |
| Q2439 | CORRECT | none |
| Q2446 | CORRECT | none |
| Q2461 | CORRECT | none |
| Q2465 | CORRECT | none |
| Q2488 | CORRECT | none |
| Q2500 | CORRECT | none |
| Q2501 | CORRECT | none |
| Q2506 | CORRECT | none |
| Q2510 | CORRECT | none |
| Q2550 | CORRECT | none |
| Q2567 | CORRECT | none |
| Q2585 | CORRECT | none |
| Q2589 | CORRECT | none |
| Q2611 | CORRECT | none |
| Q2642 | CORRECT | none |
| Q2668 | CORRECT | none |
| Q2720 | CORRECT | none |
| Q2728 | CORRECT | none |
| Q2744 | CORRECT | none |
| Q2751 | CORRECT | none |
| Q2780 | CORRECT | none |
| Q2826 | CORRECT | none |
| Q2830 | CORRECT | none |
| Q2850 | CORRECT | none |
| Q2884 | CORRECT | none |
| Q2910 | CORRECT | none |
| Q2975 | CORRECT | none |
| Q3010 | CORRECT | none |
| Q3016 | CORRECT | none |
| Q3025 | CORRECT | none |
| Q3057 | CORRECT | none |
| Q3065 | CORRECT | none |
| Q3083 | CORRECT | none |
| Q3100 | CORRECT | none |
| Q3106 | CORRECT | none |
| Q3110 | CORRECT | ADVC-02: incorrect option 4 reason |
| Q3118 | CORRECT | none |
| Q3123 | CORRECT | none |
| Q3245 | CORRECT | none |
| Q3253 | CORRECT | none |
| Q3264 | CORRECT | none |
| Q3282 | CORRECT | none |
| Q3283 | CORRECT | none |
| Q3291 | CORRECT | none |
| Q3296 | CORRECT | none |
| Q3322 | CORRECT | none |
| Q3331 | CORRECT | none |
| Q3350 | CORRECT | none |
| Q3352 | DEBATABLE — option 2 | ADVC-03: conflicting release requirements |
| Q3368 | CORRECT | none |
| Q6009 | CORRECT | none |
| Q6019 | CORRECT | none |
| Q6022 | CORRECT | none |
| Q6025 | CORRECT | none |
| Q6100 | CORRECT | none |
| Q6104 | CORRECT | none |
| Q6112 | CORRECT | none |
| Q6121 | CORRECT | none |
| Q6137 | CORRECT | none |
| Q6207 | CORRECT | none |
| Q6209 | CORRECT | none |
| Q6213 | CORRECT | none |
| Q6217 | CORRECT | none |
| Q6232 | CORRECT | none |
| Q6240 | CORRECT | none |
| Q6300 | CORRECT | none |
| Q6301 | CORRECT | none |
| Q6302 | CORRECT | none |
| Q6304 | CORRECT | none |
| Q6305 | CORRECT | none |
| Q6313 | CORRECT | none |
| Q6314 | CORRECT | none |
| Q6327 | CORRECT | none |
| Q6328 | CORRECT | none |
| Q6335 | CORRECT | none |
| Q6403 | CORRECT | none |
| Q6405 | CORRECT | none |
| Q6408 | CORRECT | none |
| Q6410 | CORRECT | none |
| Q6416 | CORRECT | none |
| Q6424 | CORRECT | none |
| Q6432 | CORRECT | none |
| Q6509 | CORRECT | none |
| Q6511 | CORRECT | none |
| Q6532 | CORRECT | none |
| Q6536 | CORRECT | none |
| Q6539 | CORRECT | none |
| Q6542 | CORRECT | none |
| Q6608 | CORRECT | none |
| Q6621 | CORRECT | none |
| Q6629 | CORRECT | none |
| Q6638 | CORRECT | none |

**ADVC-01 — high — OPEN: Q2425: Segmentation is incorrectly described as eliminating compromise paths**

Evidence: The overall explanation says “a compromise elsewhere cannot reach it and a compromise of it cannot spread.” The required telemetry and jump-host connections remain permitted. A compromised jump host can still reach the controller; permitted communications also leave potential attack paths involving the building-management server. Segmentation reduces exposure and restricts lateral movement; it does not guarantee isolation from compromise. [MITRE ATT&CK: Network Segmentation](https://attack.mitre.org/mitigations/M1030/).

Suggested correction: Replace the absolute claim with: “This limits access and potential lateral movement to the required connections, reducing risk while preserving functionality.” Retain key **3**.

**ADVC-02 — medium — OPEN: Q3110: Blocking TCP 636 does not necessarily force unencrypted LDAP**

Evidence: Option 4’s reason says blocking port 636 forces traffic onto “the unprotected port.” LDAP on TCP 389 can establish TLS through StartTLS. Port number alone does not establish whether the session is encrypted. The sample correctly recognizes this in Q6304. [RFC 4511 §5.2](https://www.rfc-editor.org/rfc/rfc4511.html#section-5.2), [RFC 4513 §3](https://www.rfc-editor.org/rfc/rfc4513.html#section-3).

Suggested correction: “Blocking TCP 636 prevents implicit-TLS LDAP connections but leaves the observed clear-text binds on TCP 389 unchanged; it does not enforce encryption.” Retain key **3**.

**ADVC-03 — medium — OPEN: Q3352: Baselining findings conflicts with the stated release policy**

Evidence: The policy requires every release to have **no open high-severity findings**. Keyed option 4 leaves 300 existing high findings open under a remediation plan. Keeping a gate enabled while changing it to block only new findings does not satisfy that stated condition. Gates can independently evaluate new code and overall code. [SonarSource: Understanding quality gates](https://docs.sonarsource.com/sonarqube-cloud/standards/managing-quality-gates/introduction-to-quality-gates).

Option **2** is defensible under strict enforcement of the gate, although it misses the regulatory deadline. Consequently, no option satisfies every stated constraint; the intended key depends on an unstated exception.

Suggested correction: Explicitly state that the policy permits approved, time-limited exceptions for existing findings while blocking new high findings. Then option **4** becomes unambiguous, and its explanation should identify that exception.

Summary:

- **100 items reviewed:** 99 CORRECT, 1 DEBATABLE, 0 WRONG.
- **3 findings affecting 3 items:** 1 high, 2 medium, 0 low.
- **97 items without findings.**
- No substantive give-away cues or objective-fit mismatches identified.

**Overall verdict: FAIL**