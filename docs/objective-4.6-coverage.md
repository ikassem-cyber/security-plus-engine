# Objective 4.6 coverage checklist (complete, 2026-11-06)

Objective 4.6: *Given a scenario, implement and maintain identity and access management.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_4_6.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 4.6-T01 | Provisioning/de-provisioning user accounts | 4.6-C01 | 4.6-S01 | official term only (agent-written, caveated) | Q0930, Q0931 | Q1002 |
| 4.6-T02 | Permission assignments and implications | 4.6-C02 | 4.6-S01 | official term only (agent-written, caveated) | Q0932, Q0933 | Q1003 |
| 4.6-T03 | Identity proofing | 4.6-C03 | 4.6-S01 | primary source | Q0934, Q0935 | Q1004 |
| 4.6-T04 | Federation | 4.6-C04 | 4.6-S02 | primary source | Q0936, Q0937 | Q1005 |
| 4.6-T05 | Single sign-on (SSO) | 4.6-C05 | 4.6-S02 | primary source | Q0938, Q0939 | Q1006 |
| 4.6-T06 | Lightweight Directory Access Protocol (LDAP) | 4.6-C08 | 4.6-S03 | primary source | Q0944, Q0945 | Q1009 |
| 4.6-T07 | Open authorization (OAuth) | 4.6-C09 | 4.6-S03 | primary source | Q0946, Q0947 | Q1010 |
| 4.6-T08 | Security Assertions Markup Language (SAML) | 4.6-C10 | 4.6-S03 | official term only (agent-written, caveated) | Q0948, Q0949 | Q1011 |
| 4.6-T09 | Interoperability | 4.6-C06 | 4.6-S02 | official term only (agent-written, caveated) | Q0940, Q0941 | Q1007 |
| 4.6-T10 | Attestation | 4.6-C07 | 4.6-S02 | official term only (agent-written, caveated) | Q0942, Q0943 | Q1008 |
| 4.6-T11 | **Access controls** (heading) | taught through its children | - | - | - | - |
| 4.6-T12 | Mandatory | 4.6-C11 | 4.6-S04 | primary source | Q0950, Q0951 | Q1012 |
| 4.6-T13 | Discretionary | 4.6-C12 | 4.6-S04 | primary source | Q0952, Q0953 | Q1013 |
| 4.6-T14 | Role-based | 4.6-C13 | 4.6-S04 | primary source | Q0954, Q0955 | Q1014 |
| 4.6-T15 | Rule-based | 4.6-C14 | 4.6-S04 | official term only (agent-written, caveated) | Q0956, Q0957 | Q1015 |
| 4.6-T16 | Attribute-based | 4.6-C15 | 4.6-S04 | primary source | Q0958, Q0959 | Q1016 |
| 4.6-T17 | Time-of-day restrictions | 4.6-C16 | 4.6-S05 | official term only (agent-written, caveated) | Q0960, Q0961 | Q1017 |
| 4.6-T18 | Least privilege | 4.6-C17 | 4.6-S05 | primary source | Q0962, Q0963 | Q1018 |
| 4.6-T19 | Multifactor authentication | 4.6-C35 | 4.6-S06 | primary source | Q0998, Q0999 | Q1019 |
| 4.6-T20 | **Implementations** (heading) | taught through its children | - | - | - | - |
| 4.6-T21 | Biometrics | 4.6-C18 | 4.6-S06 | primary source | Q0964, Q0965 | Q1020 |
| 4.6-T22 | Hard/soft authentication tokens | 4.6-C19 | 4.6-S06 | official term only (agent-written, caveated) | Q0966, Q0967 | Q1021 |
| 4.6-T23 | Security keys | 4.6-C20 | 4.6-S06 | official term only (agent-written, caveated) | Q0968, Q0969 | Q1022 |
| 4.6-T24 | **Factors** (heading) | taught through its children | - | - | - | - |
| 4.6-T25 | Something you know | 4.6-C21 | 4.6-S07 | official term only (agent-written, caveated) | Q0970, Q0971 | Q1023 |
| 4.6-T26 | Something you have | 4.6-C22 | 4.6-S07 | official term only (agent-written, caveated) | Q0972, Q0973 | Q1024 |
| 4.6-T27 | Something you are | 4.6-C23 | 4.6-S07 | official term only (agent-written, caveated) | Q0974, Q0975 | Q1025 |
| 4.6-T28 | Somewhere you are | 4.6-C24 | 4.6-S07 | official term only (agent-written, caveated) | Q0976, Q0977 | Q1026 |
| 4.6-T29 | **Password concepts** (heading) | taught through its children | - | - | - | - |
| 4.6-T30 | **Password best practices** (heading) | taught through its children | - | - | - | - |
| 4.6-T31 | Length | 4.6-C25 | 4.6-S08 | primary source | Q0978, Q0979 | Q1027 |
| 4.6-T32 | Complexity | 4.6-C26 | 4.6-S08 | primary source | Q0980, Q0981 | Q1028 |
| 4.6-T33 | Reuse | 4.6-C27 | 4.6-S08 | official term only (agent-written, caveated) | Q0982, Q0983 | Q1029 |
| 4.6-T34 | Expiration | 4.6-C28 | 4.6-S08 | primary source | Q0984, Q0985 | Q1030 |
| 4.6-T35 | Age | 4.6-C29 | 4.6-S08 | official term only (agent-written, caveated) | Q0986, Q0987 | Q1031 |
| 4.6-T36 | Password managers | 4.6-C30 | 4.6-S09 | official term only (agent-written, caveated) | Q0988, Q0989 | Q1032 |
| 4.6-T37 | Passwordless | 4.6-C31 | 4.6-S09 | official term only (agent-written, caveated) | Q0990, Q0991 | Q1033 |
| 4.6-T38 | Privileged access management tools | 4.6-C36 | 4.6-S10 | official term only (agent-written, caveated) | Q1000, Q1001 | Q1034 |
| 4.6-T39 | Just-in-time permissions | 4.6-C32 | 4.6-S10 | official term only (agent-written, caveated) | Q0992, Q0993 | Q1035 |
| 4.6-T40 | Password vaulting | 4.6-C33 | 4.6-S10 | official term only (agent-written, caveated) | Q0994, Q0995 | Q1036 |
| 4.6-T41 | Ephemeral credentials | 4.6-C34 | 4.6-S10 | official term only (agent-written, caveated) | Q0996, Q0997 | Q1037 |

## Totals

- 36 concepts in 10 sections. 2 diagrams, 6 comparisons, 2 worked examples, 2 classification exercises.
- 72 scenario-based assessment questions (Q0930–Q1001). Difficulty: {'medium': 66, 'easy': 3, 'hard': 3}. Answer positions: {1: 18, 2: 18, 3: 18, 4: 18}.
- 36 knowledge checks (Q1002–Q1037), one per concept, never used in assessments.
- Definition basis: 15 primary source, 21 agent-written (named in the module caveats).
- Primary technical references: nist-identity-proofing, nist-federation, nist-sso, nist-abac, nist-rbac, nist-dac, nist-mac, nist-least-privilege, nist-mfa, nist-biometrics, ietf-rfc6749, ietf-rfc4511, nist-800-63b-4.

## Review

1. **Author self-review**, plus automated guards. Lengths were rebalanced, and near-copy guards caught several echoes. Check IDs follow section order.
2. **Independent pass 1.** The reviewer verified the SP 800-63B-4 password requirements verbatim, along with seven NIST glossary pages. The module was not ready:
   - Attestation was taught in one sense only, while a check treated the other sense as wrong.
   - About 20 lesson give-aways.
   - Quotes were blended or overstated.
   - Item defects: rationale errors, passkey wording, duplicate items, absolutes, and five over-rated hard items.
   - Seven near-copy checks.
   All were fixed.
3. **Verification pass.** The pass-1 fixes were confirmed. Two remaining defects were fixed afterward: an exercise item that also fit MAC, and a key that no longer fit its rewritten stem. Verdict: ready for L3 after the fixes.

Residual points:
- Device attestation is taught but not assessed.
- Some keys still bundle controls.
- The SAML, OIDC, FIDO2 and SCIM specifications were not fetched.
- 21 definitions are agent-written.
- No human expert review.

