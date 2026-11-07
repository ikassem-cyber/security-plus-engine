# Objective 4.4 coverage checklist (complete, 2026-11-06)

Objective 4.4: *Explain security alerting and monitoring concepts and tools.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_4_4.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 4.4-T01 | **Monitoring computing resources** (heading) | taught through its children | - | - | - | - |
| 4.4-T02 | Systems | 4.4-C01 | 4.4-S01 | official term only (agent-written, caveated) | Q0479, Q0480 | Q0521 |
| 4.4-T03 | Applications | 4.4-C02 | 4.4-S01 | official term only (agent-written, caveated) | Q0481, Q0482 | Q0522 |
| 4.4-T04 | Infrastructure | 4.4-C03 | 4.4-S01 | official term only (agent-written, caveated) | Q0483, Q0484 | Q0523 |
| 4.4-T05 | **Activities** (heading) | taught through its children | - | - | - | - |
| 4.4-T06 | Log aggregation | 4.4-C04 | 4.4-S02 | official term only (agent-written, caveated) | Q0485, Q0486 | Q0524 |
| 4.4-T07 | Alerting | 4.4-C05 | 4.4-S02 | official term only (agent-written, caveated) | Q0487, Q0488 | Q0525 |
| 4.4-T08 | Scanning | 4.4-C06 | 4.4-S02 | official term only (agent-written, caveated) | Q0489, Q0490 | Q0526 |
| 4.4-T09 | Reporting | 4.4-C07 | 4.4-S02 | official term only (agent-written, caveated) | Q0491, Q0492 | Q0527 |
| 4.4-T10 | Archiving | 4.4-C08 | 4.4-S02 | primary source | Q0493, Q0494 | Q0528 |
| 4.4-T11 | Alert response and remediation/validation | 4.4-C09 | 4.4-S03 | official term only (agent-written, caveated) | Q0495, Q0496 | Q0529 |
| 4.4-T12 | Quarantine | 4.4-C10 | 4.4-S03 | official term only (agent-written, caveated) | Q0497, Q0498 | Q0530 |
| 4.4-T13 | Alert tuning | 4.4-C11 | 4.4-S03 | official term only (agent-written, caveated) | Q0499, Q0500, Q0501 | Q0531 |
| 4.4-T14 | **Tools** (heading) | taught through its children | - | - | - | - |
| 4.4-T15 | Security Content Automation Protocol (SCAP) | 4.4-C12 | 4.4-S04 | primary source | Q0502, Q0503 | Q0532 |
| 4.4-T16 | Benchmarks | 4.4-C13 | 4.4-S04 | official term only (agent-written, caveated) | Q0504, Q0505 | Q0533 |
| 4.4-T17 | Agents/agentless | 4.4-C14 | 4.4-S04 | official term only (agent-written, caveated) | Q0506, Q0507 | Q0534 |
| 4.4-T18 | Security information and event management (SIEM) | 4.4-C15 | 4.4-S05 | primary source | Q0510, Q0511, Q0512 | Q0536 |
| 4.4-T19 | Antivirus | 4.4-C16 | 4.4-S05 | primary source | Q0513, Q0514 | Q0537 |
| 4.4-T20 | Data loss prevention (DLP) | 4.4-C17 | 4.4-S05 | primary source | Q0515, Q0516 | Q0538 |
| 4.4-T21 | Simple Network Management Protocol (SNMP) traps | 4.4-C18 | 4.4-S05 | official term only (agent-written, caveated) | Q0517, Q0518 | Q0539 |
| 4.4-T22 | NetFlow | 4.4-C19 | 4.4-S05 | primary source | Q0519, Q0520 | Q0540 |
| 4.4-T23 | Vulnerability scanners | 4.4-C20 | 4.4-S04 | primary source | Q0508, Q0509 | Q0535 |

## Totals

- 20 concepts in 5 sections. 2 diagrams, 6 comparisons, 3 worked examples, 3 classification exercises.
- 42 scenario-based assessment questions (Q0479–Q0520). Difficulty: {'medium': 33, 'easy': 4, 'hard': 5}. Answer positions: {1: 11, 2: 11, 3: 11, 4: 9}.
- 20 knowledge checks (Q0521–Q0540), one per concept, never used in assessments.
- Definition basis: 7 primary source, 13 agent-written (named in the module caveats).
- Primary technical references: nist-archive, nist-false-positive, nist-scap, nist-agent, nist-vulnerability-scanner, nist-siem, nist-antivirus, nist-dlp, ietf-rfc3954.

## Review

1. **Author self-review**, plus automated guards. Near-copy and reversed-copy tests caught 6 examples and exercise items and 1 knowledge check; all were rewritten. The length cue was rebalanced twice: keys first came out longest in 100% of checks, then shortest in 71% of assessments. The final key-length rank spread is 11/12/9/10.
2. **Independent pass 1.** A read-only reviewer fetched 7 NIST pages and RFC 3954. All 62 keys were correct. 6 defect groups, all fixed:
   - about 20 lesson passages restated scenarios and answers. Exam cues in "scenario: answer" form were the main source; they are now general rules.
   - one mismatched rationale
   - IPFIX and no-payload claims were presented as RFC-sourced
   - absolutes appeared only in distractors
   - absurd distractors
   - a contradictory stem
3. **Verification passes 2 and 3.** Nine remaining give-aways were rewritten, then confirmed. Verdict: ready for L3.

Residual points:
- SNMP ports, NAC VLANs, SCAP component identification and archive legal holds are taught but not separately assessed.
- The advisory overlap tool misses many give-aways that reviewers catch, so it supplements review and does not replace it.
- 13 definitions are agent-written.
- No human expert review.

