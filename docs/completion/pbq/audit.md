# PBQ interactivity and quality audit (77 PBQs)

Date 2026-11-09 · Auditor: W-PBQ, an AI agent (this is an independent AI review: not SME review, not human-verified) · Scope: QUEUED #2 item 3 in `docs/completion/resume-checkpoint.md`. Read-only: no code, PBQ data or `data/user/` was touched. Machine-readable version: `audit.json`.

**Result: 71 OK · 6 IMPROVE · 0 DEFECT.** No wrong keys or wrong feedback found. The bank does not need expanding: every recommendation below either rewrites a weak task inside an existing PBQ or replaces one weak PBQ.

## Method

- Read every PBQ in full: scenario, constraints, exhibits, each task's items, choices and solution, explanation lengths, and the debrief. Each was classified against what the real exam's performance tasks ask for (configure, analyse logs, place controls, order steps, identify from artefacts).
- Re-ran the `tools/new_pbqs.py` gate logic read-only on all 77 PBQs: validation, reference answers score full marks (partial and strict), an empty answer scores 0, select-all scores 0, a reversed order scores 0, the strict rule-table extra-allow probe, the cross-task leak check (>25% of a task), and `public_view` secret keys. **All 77 pass.** Two extra heuristics were added: small one-to-one matches (the last answer follows by elimination) and the baseline of picking the same choice for every item.
- Checked by hand the arithmetic keys of PBQ-0006, 0019, 0028, 0032, 0037 (F-205), 0045, 0051, 0057, 0058, 0075 and 0076: all correct. Also checked the DMARC key of PBQ-0025 (M6/M7) and the sensor key of PBQ-0063 against their constraints: both correct.
- Cross-checked the subitem→concept mapping in `src/security_plus_engine/data/pbq_subitems.json` against each PBQ's `concept_ids`.
- Limits: these are content judgements by an AI reviewer. Technical accuracy rests on reading the content, not on SME verification. CompTIA does not publish PBQ formats, counts or scoring, so 'exam simulation' means similarity to the publicly described task styles.

## Bank profile

- Task kinds: match 112, multi_select 61, order 18, numeric 12, rule_table 6 (match is 54% of tasks). Difficulty: {'hard': 25, 'medium': 52}.
- Exhibits: {'table': 97, 'log': 19, 'text': 3}; PBQs with no exhibit: PBQ-0004, 0005, 0006, 0008 (all from the first prototype batch).
- Exam simulation: {'high': 48, 'medium': 26, 'low': 3} · Artefact realism: {'high': 43, 'medium': 30, 'none': 4} · Cognitive demand: {'advanced': 40, 'application': 37} · Feedback: {'strong': 59, 'adequate': 18}.
- Every scored subitem has its own explanation; 32 non-rule-table explanations are under 50 characters; they are all one-fact items (e.g. PBQ-0003 T2 ports, 0008 T4 factor categories, 0028 T1 arithmetic lines), where a short explanation is enough. The debriefs run 280–878 characters.

## IMPROVE, ordered by educational impact

| # | PBQ | Impact | What | Why |
|---|---|---|---|---|
| 1 | PBQ-0004 | high | Add a wireless-controller configuration exhibit (per-SSID security mode, PMF optional/required, WPS on, TKIP fallback, guest VLAN/isolation, RADIUS server and shared-secret entries). Replace T1 and T3 with 'select every misconfigured line' and 'choose the corrected value per line' tasks on that exhibit; keep T2 (TACACS+/RADIUS/LDAPS). | Configuring wireless security is a typical performance task, and here it is not tested. T1 is answered by the constraint text and T3 is a recall checklist. Reading a configuration makes the learner find the weak settings instead of recognising option names. |
| 2 | PBQ-0006 | high | Replace T3 (RAID, off-blueprint, unmapped) with an in-blueprint 5.2 qualitative task, for example placing risks on a likelihood x impact matrix against a stated appetite. Add a small asset/threat table exhibit for T1. Add one distractor to T2 (for example 'cloud recovery with launch on declaration') so the third answer is not decided by elimination. | 31% of the points give no mastery evidence and teach content outside SY0-701. The swap also moves weight towards Domain 5, which is under-covered, without adding a PBQ. |
| 3 | PBQ-0008 | medium-high | Keep T3 (just-in-time / vault / ephemeral credentials) and T2. Replace T1 and T4 with an artefact task: an access-request log with user/device/ward attributes where the learner applies a written ABAC/RBAC rule to each request (allow/deny/step-up), or a sign-in method table where they judge which methods are true MFA. Expand the T4 feedback if it stays. Alternative within the 'replace weak items' rule: retire PBQ-0008 (it duplicates PBQ-0018/0043) and use the slot for a 2.3 vulnerability-identification PBQ built on code, config or log artefacts. | It is the most definition-driven PBQ. 4.6 is already covered by 8 PBQs, while 2.3 has no PBQ as its primary objective. |
| 4 | PBQ-0058 | medium | Lower T1 to 2 points, or replace the date arithmetic with a task assessing the listed concepts: classify each obligation as internal or external compliance, or as audit / attestation / self-assessment / regulatory examination, and state the consequence of missing it. Then map the subitems to 5.4-C20 and 5.5-C04 in pbq_subitems.json. | Half of the PBQ's points measure calendar arithmetic, not security governance. Domain 5 is under-covered, so each D5 point matters. |
| 5 | PBQ-0005 | medium | Add a certificate-details exhibit (three or four candidate certificates showing subject, SAN list, issuer, validity, key usage and chain), and change T1 to 'which certificate or mechanism satisfies each requirement, and why each other one fails'. Keep the T2 order task. Simplify the T2 prompt's ACME aside. | It turns six definition look-ups into reading an artefact, which is the skill PBQs exist to practise. Lower priority because PBQ-0017 and PBQ-0032 already practise 1.4 from artefacts. |
| 6 | PBQ-0045 | low (quick fix) | Change the T1 prompt to 'Calculate the reliability figures for the online ordering system (ORD) and the warehouse management system (WMS)'. No change to the key or the points. | The instruction does not match the field list. The answer key is correct. |

Scoring integrity for every IMPROVE change: keep the task kinds and points (except the suggested PBQ-0058 T1 reduction), have the new key pass the `tools/new_pbqs.py` gate and an independent review, install it with `tools/replace_pbq.py`, then update `pbq_subitems.json` for the changed subitems. Historical attempts are not regraded.

Optional polish (not educationally necessary):

- PBQ-0009: add one distractor each to T3 (3x3) and T4 (4x4) and lengthen T4 feedback (currently 44-58 chars).
- PBQ-0002: T2 (3 items) is implied by T1; could add a decoy cluster (e.g. a brute force on one account) to require discrimination.
- PBQ-0003: T2 port feedback is terse (24-47 chars); add why the port is or is not still needed.

## Interactivity / engine recommendations (no change made)

- **E1 (medium, web UI (rule_table))**: Rule tables are typed as free-text lines ('allow staff internet https'). Offer a row builder (one selectbox per column, add/remove/reorder rows) that produces the same rule list for grading. The 6 rule tables are the most exam-like tasks, and typing syntax adds friction without teaching anything. The grader, the hidden flows and the critical-pair rules stay the same, so scoring integrity is unaffected.
- **E2 (low, web UI (multi_select/match))**: Where an option is only an exhibit ID (PBQ-0030 T1, 0035 T2, 0036 T2, 0061 T2, 0064 T1; many match items such as 0040 T1, 0054 T1), show the referenced exhibit line beside the option, or keep the exhibit visible while answering. Learners spend effort cross-referencing instead of analysing. The real exam shows exhibits beside the task.
- **E3 (low (monitor), scoring policy)**: Match partial credit is not chance-corrected. Picking one choice for every item scores 50% on 10 tasks (PBQ-0004 T1, 0006 T4, 0012 T1, 0025 T1, 0044 T3, 0049 T2, 0050 T1, 0055 T3, 0059 T1, 0063 T2). Leave it as documented, but if 'No change needed'/'Compliant'-heavy tasks (0050 T1, 0055 T3) are ever used as mastery evidence beyond the per-subitem rule, consider treating 'no change' rows like omission subitems. Per-subitem mastery and the 0.8 fraction already limit gaming. This is a watch item, not a defect.

## Scoring-integrity and mapping observations

- 28 PBQs list 49 concept_ids that no subitem evidences; concept-coverage reports that count PBQ concept_ids overstate what the PBQs actually assess (largest: PBQ-0061 x5, PBQ-0033/0034/0035/0042/0073 x3).
- 73 of 1862 subitems are unmapped. Most are deliberate ('no change' rows, benign lines). Tasks that are entirely or mostly unmapped and worth a reviewer pass: PBQ-0006 T3 (RAID, off-blueprint), PBQ-0058 T1 (dates), PBQ-0071 T2 (preservation order: candidate 4.9 data-source concepts), PBQ-0048 T1 (4/7 steps), PBQ-0030 T3 (correct choices 'managed', 'alert').
- Rule-table test flows are scored subitems, so 4.5 (385 units) and 3.2 (143) dominate the raw evidence counts. Mastery uses per-concept fractions, so this skews only aggregate counts, not decisions.
- Doc drift: docs/completion/pbq-known-gaps.md still lists the PBQ-0042 cross-task hint as open. defect-register.md marks it Fixed, and the re-run gate check finds no leak.
- Critical-failure rules: all 6 rule tables declare `critical_rule` text and critical pairs (2–22), and pass the strict extra-allow probe. The least-privilege cap (0.5) applies. No order task uses fewer than 4 steps.

## Coverage against exam weights

Domain weights are for the whole exam (CompTIA does not publish how PBQs are distributed). Evidence % = the share of mapped subitem→concept units; rule-table flows inflate D3/D4.

| Domain | Exam weight % | PBQs (primary obj) | % of PBQs | PBQs touching | Points % (primary) | Subitem evidence % |
|---|---|---|---|---|---|---|
| 1.0 | 12 | 9 | 11.7 | 12 | 12.5 | 9.4 |
| 2.0 | 22 | 9 | 11.7 | 17 | 11.1 | 11.2 |
| 3.0 | 18 | 16 | 20.8 | 27 | 21.3 | 18.6 |
| 4.0 | 28 | 33 | 42.9 | 48 | 41.5 | 51.5 |
| 5.0 | 20 | 10 | 13.0 | 13 | 13.6 | 9.3 |

| Objective | PBQs primary | PBQs any | Evidence units |
|---|---|---|---|
| 1.1 | 1 | 1 | 25.0 |
| 1.2 | 2 | 2 | 36.0 |
| 1.3 | 1 | 3 | 30.5 |
| 1.4 | 5 | 6 | 75.8 |
| 2.1 | 1 | 1 | 25.0 |
| 2.2 | 2 | 2 | 27.0 |
| 2.3 | 0 | 3 | 9.2 |
| 2.4 | 5 | 10 | 54.4 |
| 2.5 | 1 | 2 | 84.4 |
| 3.1 | 6 | 8 | 76.4 |
| 3.2 | 3 | 10 | 143.3 |
| 3.3 | 3 | 5 | 52.7 |
| 3.4 | 4 | 7 | 61.1 |
| 4.1 | 5 | 8 | 70.8 |
| 4.2 | 2 | 2 | 26.5 |
| 4.3 | 4 | 4 | 63.5 |
| 4.4 | 1 | 3 | 32.0 |
| 4.5 | 5 | 14 | 384.9 |
| 4.6 | 5 | 8 | 103.3 |
| 4.7 | 2 | 2 | 33.0 |
| 4.8 | 5 | 9 | 126.5 |
| 4.9 | 4 | 7 | 80.9 |
| 5.1 | 1 | 3 | 30.7 |
| 5.2 | 3 | 5 | 44.1 |
| 5.3 | 1 | 3 | 20.2 |
| 5.4 | 2 | 2 | 14.3 |
| 5.5 | 1 | 2 | 15.5 |
| 5.6 | 2 | 2 | 42.0 |

Gaps, without expanding the bank:
- **Domain 2 is under-represented** (11.7% of PBQs as primary objective vs a 22% weight). **2.3 (vulnerabilities) has no PBQ as its primary objective** and the fewest evidence units (9.2). 2.1 and 2.5 each have one. Best lever: the PBQ-0008 alternative (replace it with a 2.3 artefact PBQ).
- **Domain 5 is under-represented** (13.0% vs 20%). 5.4 (14.3 units), 5.5 (15.5) and 5.3 (20.2) are thin. Levers: the PBQ-0006 T3 → 5.2 swap and the PBQ-0058 T1 rework.
- **Domain 4 is over-represented** (42.9% vs 28%; 4.5 touches 14 PBQs). This is acceptable for PBQ-style practice (logs and configuration are D4-heavy), but replacements should not add more D4.
- Domain 1 (11.7% vs 12%) and Domain 3 (20.8% vs 18%) are in line.

## Per-PBQ classification

Sim = exam-task similarity; Art = artefact realism; Demand = highest cognitive level; Sub = mapped/total subitems; Gate = read-only gate re-run.

| PBQ | Obj | Tasks (kind:pts) | Exhibits | Sim | Art | Demand | Feedback | Sub | Gate | Class | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PBQ-0001 | 4.5, 3.2, 2.5 | multi:2 rules:8 | table | high | high | advanced | strong | 155/157 | pass | **OK** | Audit a live rule base, then build a least-privilege replacement graded on 152 hidden flows with critical pairs; benchmark item. |
| PBQ-0002 | 4.9, 2.4, 4.8 | multi:4 match:3 order:3 | log | high | high | application | adequate | 18/18 | pass | **OK** | Real auth-log triage; minor: T2 has only 3 items and follows directly from T1. |
| PBQ-0003 | 4.5 | match:6 multi:4 | table | medium | medium | application | adequate | 15/15 | pass | **OK** | Exam-typical protocol/port migration; recall-leaning, T2 feedback terse (24-47 chars) but sufficient for port facts. |
| PBQ-0004 | 4.1, 3.2 | match:2 match:3 multi:3 | none | low | none | application | adequate | 11/11 | pass; T1 single-choice-for-all scores 0.50 | **IMPROVE** | No exhibit. T1 (2 items) is answered by the constraint itself ('no deprecated protocol' removes 3 of 5 choices; staff=Enterprise, guest=Personal follows from the scenario); T2 has 3 items; T3 is a recall checklist. |
| PBQ-0005 | 1.4 | match:6 order:3 | none | low | none | application | adequate | 12/12 | pass | **IMPROVE** | No exhibit. T1 is six definition look-ups (SAN, wildcard, stapling, pinning, CSR, self-signed); order task is the standard enrollment sequence; overlaps PBQ-0017/0032, which test the same ideas from artefacts. |
| PBQ-0006 | 5.2, 3.4 | numeric:4 match:3 match:4 match:2 | none | medium | none | application | adequate | 9/13 | pass; T2 bijection 3x3 (last by elimination); T4 single-choice-for-all scores 0.50 | **IMPROVE** | No exhibit. T3 RAID (4 of 13 pts) is not an SY0-701 concept in this curriculum and all 4 subitems are unmapped, so 31% of the points teach off-blueprint content and give no evidence; T2 is a 3x3 one-to-one match (last answer by elimination); T4 has 2 items. T1 ALE numeric is sound. |
| PBQ-0007 | 4.3 | match:5 multi:3 | table | high | high | advanced | adequate | 7/10 | pass | **OK** | KEV/exposure-driven triage from a scan table; 4.3-C14 and 4.3-C18 listed but not evidenced by any subitem. |
| PBQ-0008 | 4.6 | match:4 match:3 multi:3 match:2 order:2 | none | low | none | application | adequate | 21/21 | pass; T4 bijection 4x4 (last by elimination) | **IMPROVE** | No exhibit; 4 of 5 tasks are definition matching (MAC/DAC/RBAC/ABAC, SAML/OAuth/LDAP, factor categories, lifecycle order). T4 is a 4x4 one-to-one match with one-line feedback. Largely duplicates PBQ-0018 (models, factors) and PBQ-0043 (federation). T3 (remove standing privilege) is the only judgement task. |
| PBQ-0009 | 5.6 | multi:4 order:2 match:3 match:2 multi:3 | log | high | high | application | adequate | 24/25 | pass; T3 bijection 3x3 (last by elimination); T4 bijection 4x4 (last by elimination) | **OK** | Real phishing-message indicators. Minor polish only: T3 (3x3) and T4 (4x4) are one-to-one matches and T4 feedback is one line. |
| PBQ-0010 | 2.4, 2.3, 4.9, 3.2 | match:5 multi:3 | log | high | high | advanced | strong | 17/17 | pass | **OK** | Decoded WAF log with status/size cues; escalation task needs evidence of success, not just attempts. |
| PBQ-0011 | 4.8 | order:3 match:4 multi:3 | table | medium | medium | application | adequate | 21/21 | pass; T2 bijection 7x7 (last by elimination) | **OK** | IR phases and order of volatility from a timeline; T2 is a 7x7 one-to-one match (large enough not to be trivial). |
| PBQ-0012 | 3.1, 4.1, 2.3 | match:4 multi:3 | table | high | high | application | adequate | 17/17 | pass; T1 single-choice-for-all scores 0.50 | **OK** | CSPM scan triage plus shared-responsibility split; 'Customer' for every T1 item scores 50% (plain per-item credit). |
| PBQ-0013 | 3.2, 3.1, 4.5 | match:5 rules:6 | table | high | medium | advanced | strong | 68/68 | pass | **OK** | Zone placement + inter-zone rule table (58 flows, 22 critical pairs). |
| PBQ-0014 | 3.3, 4.5 | match:3 match:4 multi:3 | table | medium | medium | application | adequate | 17/18 | pass; T2 bijection 6x6 (last by elimination) | **OK** | Classification against the company's own policy exhibit; T2 is a 6x6 one-to-one match. |
| PBQ-0015 | 2.4, 4.8, 4.5 | match:5 multi:3 | table | high | high | application | adequate | 15/15 | pass | **OK** | Malware typing from EDR behaviour; containment choices respect evidence preservation. |
| PBQ-0016 | 4.1, 4.5 | multi:3 match:6 order:2 | table | high | high | advanced | strong | 18/23 | pass | **OK** | Baseline drift audit; cross-task leak fixed (compliant rows + 'No change needed'). |
| PBQ-0017 | 1.4 | match:6 multi:3 match:5 | table | high | high | advanced | strong | 17/17 | pass | **OK** | Certificate-error diagnosis from chain/validity evidence. |
| PBQ-0018 | 4.6 | match:6 multi:3 multi:3 | table | medium | medium | application | adequate | 20/20 | pass | **OK** | Least-privilege trimming of a requested role; MFA traps (two biometrics, two OTPs). |
| PBQ-0019 | 3.4, 5.2 | numeric:4 order:3 match:4 | table, table | high | medium | advanced | strong | 13/13 | pass | **OK** | Restore-set counting and data-loss hours verified (5, 2, 14, 62); dependency-driven recovery order. |
| PBQ-0020 | 4.3 | match:6 multi:3 order:3 | table | high | high | advanced | strong | 18/18 | pass | **OK** | Credentialed vs non-credentialed reconciliation (TP/FP/FN/TN); unpatchable-device handling. |
| PBQ-0021 | 5.3 | match:6 multi:4 | table | medium | medium | application | adequate | 16/16 | pass; T1 bijection 8x8 (last by elimination) | **OK** | Agreement types and vendor due diligence; T1 is an 8x8 one-to-one match. |
| PBQ-0022 | 3.1, 4.5, 3.2 | match:4 rules:6 | table, table | high | high | advanced | strong | 83/83 | pass | **OK** | Change-request review of security-group rules + rule table (75 flows). |
| PBQ-0023 | 4.9, 2.4, 4.4, 4.6 | match:7 multi:4 | table, log | high | high | advanced | strong | 15/15 | pass | **OK** | IdP sign-in correlation (MFA fatigue, spraying, impossible travel, service-account misuse); 4.6-C05 listed but not evidenced. |
| PBQ-0024 | 4.8 | order:3 multi:4 match:7 | log | high | high | advanced | strong | 23/23 | pass | **OK** | Chain-of-custody log audit incl. hash mismatch; acquisition order. |
| PBQ-0025 | 4.5 | match:8 multi:4 | table, table | high | high | advanced | strong | 16/16 | pass; T1 single-choice-for-all scores 0.50 | **OK** | SPF/DKIM/DMARC with aspf=s/adkim=r/sp=reject; key verified for M6/M7. |
| PBQ-0026 | 3.1, 4.6 | multi:4 match:6 | log | high | high | advanced | strong | 18/18 | pass | **OK** | Effective-permission analysis of an IAM policy; 3.1-C01/C03 listed but not evidenced. |
| PBQ-0027 | 2.4, 4.9, 4.8, 4.5 | match:5 numeric:3 multi:4 | log, log | high | high | advanced | strong | 15/16 | pass | **OK** | Beaconing, DGA and tunnelling from DNS/proxy logs, with measured beacon interval. |
| PBQ-0028 | 5.2 | numeric:3 match:5 multi:3 | table, table | high | high | advanced | strong | 17/17 | pass | **OK** | Risk register completion (values verified) and appetite-based treatment. |
| PBQ-0029 | 3.4, 5.2 | match:6 order:3 match:5 | table, table | high | medium | advanced | strong | 17/17 | pass | **OK** | Cheapest site meeting RTO/RPO with hosting restrictions; DR test order. |
| PBQ-0030 | 4.6 | multi:4 match:5 multi:3 | log | high | high | advanced | strong | 19/23 | pass | **OK** | PAM log audit against a JIT standard. Mapping note: T3 correct choices 'managed' and 'alert' are unmapped. |
| PBQ-0031 | 4.8, 4.9 | order:3 match:6 match:5 | table | medium | medium | advanced | strong | 21/21 | pass | **OK** | BEC playbook execution incl. 'do not do' actions and evidence-source selection. |
| PBQ-0032 | 1.4 | match:6 numeric:4 multi:3 | table, log | high | high | advanced | strong | 14/16 | pass | **OK** | Key-protection components; certificate-inventory date arithmetic verified (390, 68, 3, 8.5). |
| PBQ-0033 | 3.3, 4.4 | match:6 match:5 multi:4 | table, log | high | high | advanced | strong | 19/19 | pass | **OK** | DLP tuning from an incident queue (Luhn, OCR, exceptions); data-state mapping. |
| PBQ-0034 | 4.5, 3.2 | match:5 rules:6 | table, table, text, table | high | high | advanced | strong | 89/89 | pass | **OK** | ACL/NAT ticket diagnosis from real config + rule table (84 flows). |
| PBQ-0035 | 1.2, 3.2 | match:5 multi:4 match:4 | table, table, log | high | high | advanced | strong | 28/28 | pass | **OK** | Zero-trust group assignment and monitor-mode log evaluation; NIST 800-207 component mapping. |
| PBQ-0036 | 3.2, 4.5 | match:8 multi:5 | log | high | high | advanced | strong | 22/22 | pass | **OK** | IPsec/IKE design and draft-config review against a crypto standard. |
| PBQ-0037 | 4.3, 1.3 | order:3 numeric:5 match:6 | table, table, table | high | high | advanced | strong | 17/17 | pass | **OK** | Ring rollout and SLA arithmetic (F-205 6 days overdue verified). |
| PBQ-0038 | 1.3 | multi:5 order:3 match:6 | table, table | high | high | application | strong | 22/23 | pass | **OK** | CAB review of a real change request against policy and environment notes. |
| PBQ-0039 | 2.2, 4.5 | multi:3 match:7 multi:4 | text | high | high | advanced | strong | 20/22 | pass | **OK** | Raw-header analysis: what SPF/DKIM/DMARC pass does and does not prove. |
| PBQ-0040 | 4.9, 2.4 | match:5 multi:4 order:3 | log | high | high | advanced | strong | 31/31 | pass | **OK** | Windows Security event IDs (4624/4625/4672/4720/4732/1102) and ATT&CK-style ordering. |
| PBQ-0041 | 4.8, 3.4, 2.4 | multi:4 order:3 multi:3 | table | high | high | application | strong | 21/21 | pass | **OK** | Playbook-rule containment scoping from a host table. |
| PBQ-0042 | 3.1, 4.1 | multi:5 match:10 | text, table | high | high | advanced | strong | 16/24 | pass | **OK** | Kubernetes manifest review; the earlier cross-task hint is fixed (T2 lists all 12 settings); docs/completion/pbq-known-gaps.md still calls it open (stale). 3.1-C01, 4.1-C02, 4.1-C04 not evidenced. |
| PBQ-0043 | 4.6 | match:6 match:4 | table, table | high | high | advanced | strong | 10/10 | pass | **OK** | SAML/OIDC failures from decoded assertion/token fields (audience, skew, alg none, issuer). |
| PBQ-0044 | 4.2, 3.3, 4.8 | match:6 multi:4 match:4 | table, log, table | high | high | application | strong | 17/18 | pass; T3 single-choice-for-all scores 0.50 | **OK** | NIST 800-88 sanitization, custody-log gaps and legal-hold retention decisions. |
| PBQ-0045 | 5.2, 3.4 | numeric:5 match:5 multi:4 | log, table | high | high | advanced | strong | 17/17 | pass | **IMPROVE** | Key correct (ORD MTTR 3, MTBF 537, 99.44%, WMS MTTR 9), but the T1 prompt says 'the online ordering system's (ORD) reliability figures' while field 4 asks for WMS MTTR: an unclear instruction that can make a learner doubt the exhibit. |
| PBQ-0046 | 1.4, 4.5, 2.4 | multi:4 match:5 match:3 | table, log | high | high | advanced | strong | 26/27 | pass | **OK** | TLS scan + nginx config review against a written policy. |
| PBQ-0047 | 4.3, 2.3 | match:6 match:4 multi:3 | table, table | high | high | advanced | strong | 24/25 | pass | **OK** | SBOM version-range triage incl. transitive dependencies and KEV priority. |
| PBQ-0048 | 4.7 | order:3 multi:4 match:4 | table | medium | medium | application | adequate | 19/23 | pass | **OK** | SOAR playbook design under an approval standard. Mapping note: T1 order steps o2/o4/o5/o6 unmapped. |
| PBQ-0049 | 2.4, 1.4, 4.6 | match:5 match:4 multi:4 | log, table | high | high | advanced | strong | 17/18 | pass; T2 single-choice-for-all scores 0.50 | **OK** | Attack typing from SIEM bursts and storage-scheme exposure (identical unsalted MD5 hashes). |
| PBQ-0050 | 4.6, 5.1 | match:6 match:4 | table, table | high | high | application | strong | 14/17 | pass; T1 single-choice-for-all scores 0.50 | **OK** | Joiner/mover/leaver reconciliation; 'Compliant' for every T1 row scores 50% (plain per-item credit). |
| PBQ-0051 | 3.4 | match:4 multi:4 numeric:3 | table | high | medium | advanced | strong | 15/16 | pass | **OK** | Ransomware-resilient backup design; retention count (26) verified. |
| PBQ-0054 | 5.1 | match:4 multi:4 match:4 | table, table, table | medium | high | application | strong | 25/25 | pass | **OK** | Policy/standard/procedure/guideline filing and charter compliance. |
| PBQ-0055 | 3.1, 3.2 | match:4 multi:4 match:4 | table | high | high | advanced | strong | 26/30 | pass; T3 single-choice-for-all scores 0.50 | **OK** | Cloud network design review (routes, NAT, endpoints, flow logs). |
| PBQ-0057 | 4.1 | match:4 multi:4 numeric:2 | table, table | high | high | application | strong | 19/19 | pass | **OK** | MDM settings by ownership model plus compliance-date arithmetic (verified). |
| PBQ-0058 | 5.4, 5.5, 5.3 | numeric:5 match:5 | table | medium | medium | application | adequate | 5/10 | pass | **IMPROVE** | T1 (5 of 10 pts) is calendar arithmetic (add months/days, weekend roll-forward); keys verified correct, but all five fields are unmapped and 5.4-C20 (compliance monitoring) and 5.5-C04 (self-assessment) are never evidenced. Only T2 (5 items) assesses the stated objectives. |
| PBQ-0059 | 1.1 | match:4 match:4 multi:4 | table, table | medium | medium | application | strong | 25/25 | pass; T1 single-choice-for-all scores 0.50 | **OK** | Category vs type with a shared 13-choice list (good distractor design); compensating controls. |
| PBQ-0060 | 2.1 | match:4 match:4 multi:4 | table | medium | medium | application | strong | 25/25 | pass | **OK** | Actor type, motivation and evidence-bounded attributes; 2.1-C16 not evidenced. |
| PBQ-0061 | 5.4, 5.1 | match:4 multi:4 match:3 | table, table | medium | medium | application | adequate | 15/19 | pass | **OK** | Privacy roles and monitoring gaps. Mapping note: 5 listed concepts (5.4-C01/C09/C10/C14/C21) have no subitem evidence. |
| PBQ-0062 | 5.5, 5.3 | match:5 match:5 multi:4 | table, table | medium | medium | application | strong | 17/18 | pass | **OK** | Audit/assessment type, pen-test knowledge level and independence threats. |
| PBQ-0063 | 3.2 | match:5 match:4 multi:4 | table, table | medium | medium | application | strong | 17/17 | pass; T2 single-choice-for-all scores 0.50 | **OK** | Device choice and fail-open/closed placement driven by explicit constraints. |
| PBQ-0064 | 1.2 | multi:4 match:6 match:5 | table, table, table | medium | medium | application | strong | 19/19 | pass | **OK** | Control vs data plane, policy evaluation and deception technology. |
| PBQ-0065 | 2.5, 4.1 | rules:6 match:7 | table | high | high | advanced | strong | 53/54 | pass | **OK** | Host firewall rule table (47 flows) plus hardening findings. |
| PBQ-0066 | 4.1, 3.1 | match:5 multi:4 | table | medium | medium | application | strong | 13/13 | pass | **OK** | ICS/IoT hardening under availability constraints. |
| PBQ-0067 | 4.5 | match:7 rules:6 | table | high | medium | advanced | strong | 63/63 | pass | **OK** | Filtering methods plus office rule table (56 flows). |
| PBQ-0068 | 1.4, 3.3 | match:6 match:4 | table, table | medium | medium | application | strong | 10/10 | pass | **OK** | Encryption level and key-establishment method selection. |
| PBQ-0069 | 4.2 | match:4 match:4 order:3 | table, table | medium | medium | application | strong | 18/19 | pass | **OK** | Asset lifecycle activities, reconciliation actions, decommissioning order. |
| PBQ-0070 | 4.4 | match:3 match:5 multi:4 | table, table | high | high | advanced | strong | 19/19 | pass | **OK** | SIEM validation (TP/FP/FN/TN) and tuning under a written standard. |
| PBQ-0071 | 4.9 | match:5 order:3 multi:4 | table, table | medium | medium | advanced | strong | 17/23 | pass | **OK** | Data-source selection and retention-driven preservation order. Mapping note: T2 order (3 pts) is entirely unmapped. |
| PBQ-0072 | 4.7 | match:5 match:5 | table, table | medium | medium | application | strong | 14/15 | pass; T1 bijection 9x9 (last by elimination) | **OK** | Automation use cases and design risks; T1 is a 9x9 one-to-one match (large). |
| PBQ-0073 | 2.2 | match:5 match:5 | table | medium | medium | application | adequate | 18/18 | pass | **OK** | Threat-vector classification and business-constrained mitigations; 2.2-C01/C03/C13 not evidenced. |
| PBQ-0074 | 4.8 | match:4 match:5 multi:4 | table, table | medium | medium | application | strong | 21/22 | pass | **OK** | Exercise types, after-action corrective actions, tabletop design. |
| PBQ-0075 | 5.6 | numeric:4 match:5 multi:4 | table, table | high | high | advanced | strong | 18/18 | pass | **OK** | Campaign-rate arithmetic (verified) and evidence-supported conclusions. |
| PBQ-0076 | 3.4 | match:5 numeric:5 match:3 | table, table | high | medium | advanced | strong | 16/16 | pass | **OK** | HA technique selection and UPS/generator runtime arithmetic (verified). |
| PBQ-0077 | 3.3 | match:4 match:5 multi:3 | table, table | medium | medium | application | strong | 24/24 | pass | **OK** | Data types, sovereignty and protection methods. |
| PBQ-0078 | 2.4 | match:5 match:5 | log | high | high | application | strong | 21/22 | pass | **OK** | Alert-board indicator typing and first response. |
| PBQ-0079 | 4.1, 1.3 | match:5 match:5 | table, table | medium | medium | application | strong | 15/17 | pass | **OK** | AppSec technique selection and change-plan technical implications. |
| PBQ-0080 | 3.1 | match:5 match:5 multi:4 | table, table | medium | medium | application | strong | 25/25 | pass | **OK** | Architecture model selection and consideration labelling. |
