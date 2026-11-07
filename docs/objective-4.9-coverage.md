# Objective 4.9 coverage checklist (complete, 2026-11-06)

Objective 4.9: *Given a scenario, use data sources to support an investigation.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_4_9.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 4.9-T01 | **Log data** (heading) | taught through its children | - | - | - | - |
| 4.9-T02 | Firewall logs | 4.9-C01 | 4.9-S01 | primary source | Q0444, Q0445 | Q0468 |
| 4.9-T03 | Application logs | 4.9-C02 | 4.9-S02 | official term only (agent-written, caveated) | Q0448, Q0449 | Q0470 |
| 4.9-T04 | Endpoint logs | 4.9-C03 | 4.9-S02 | official term only (agent-written, caveated) | Q0450, Q0451, Q0452 | Q0471 |
| 4.9-T05 | OS-specific security logs | 4.9-C04 | 4.9-S02 | official term only (agent-written, caveated) | Q0453, Q0454 | Q0472 |
| 4.9-T06 | IPS/IDS logs | 4.9-C05 | 4.9-S01 | primary source | Q0446, Q0447 | Q0469 |
| 4.9-T07 | Network logs | 4.9-C06 | 4.9-S03 | official term only (agent-written, caveated) | Q0455, Q0456 | Q0473 |
| 4.9-T08 | Metadata | 4.9-C07 | 4.9-S03 | primary source | Q0457, Q0458, Q0459 | Q0474 |
| 4.9-T09 | **Data sources** (heading) | taught through its children | - | - | - | - |
| 4.9-T10 | Vulnerability scans | 4.9-C08 | 4.9-S04 | primary source | Q0462, Q0463 | Q0476 |
| 4.9-T11 | Automated reports | 4.9-C09 | 4.9-S04 | official term only (agent-written, caveated) | Q0464, Q0465 | Q0477 |
| 4.9-T12 | Dashboards | 4.9-C10 | 4.9-S04 | official term only (agent-written, caveated) | Q0466, Q0467 | Q0478 |
| 4.9-T13 | Packet captures | 4.9-C11 | 4.9-S03 | official term only (agent-written, caveated) | Q0460, Q0461 | Q0475 |

## Totals

- 11 concepts in 4 sections. 2 diagrams, 4 comparisons, 3 worked examples, 2 classification exercises.
- 24 scenario-based assessment questions (Q0444–Q0467). Difficulty: {'medium': 21, 'hard': 2, 'easy': 1}. Answer positions: {1: 7, 2: 6, 3: 6, 4: 5}.
- 11 knowledge checks (Q0468–Q0478), one per concept, never used in assessments.
- Definition basis: 4 primary source, 7 agent-written (named in the module caveats).
- Primary technical references: nist-log, nist-firewall, nist-ids-ips, nist-audit-log, nist-metadata, nist-vulnerability-scanning.

## Review

1. **Author self-review**, plus automated guards. The near-copy, reversed-copy and content-independence tests caught 7 lesson examples and exercise items, and one knowledge check (Q0469), that echoed assessments. All were rewritten. The length cue was rebalanced: the key had been longest in 75% of items.
2. **Independent pass 1.** A read-only reviewer fetched 8 NIST glossary pages. All keys were correct. 3 defects, all fixed:
   - an overstated `nist-log` citation
   - lesson text restating 7 scenarios
   - inflated hard labels
   - plus accuracy fixes, including a second defensible answer in EX01 item 4 because Windows can audit process creation
3. **Verification pass.** Three passages still gave away Q0449, Q0465 and Q0463; they were generalized. The advisory tool `tools/lesson_overlap.py` was extended to check adjacent sentence pairs because it had missed these.

Residual points:
- SIEM correlation, syslog, NTP and retention are covered in 4.4 rather than assessed here.
- Some medium distractors are easy to rule out.
- 7 definitions are agent-written.
- No human expert review.

