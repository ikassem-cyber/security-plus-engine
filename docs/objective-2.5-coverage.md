# Objective 2.5 coverage checklist (complete, 2026-11-06)

Objective 2.5: *Explain the purpose of mitigation techniques used to secure the enterprise*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_2_5.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 2.5-T01 | Segmentation | 2.5-C01 | 2.5-S01 | official term only (agent-written, caveated) | Q1374, Q1375 | Q1414 |
| 2.5-T02 | Access control | 2.5-C02 | 2.5-S01 | official term only (agent-written, caveated) | Q1376, Q1377 | Q1415 |
| 2.5-T03 | Access control list (ACL) | 2.5-C11 | 2.5-S03 | official term only (agent-written, caveated) | Q1394, Q1395 | Q1424 |
| 2.5-T04 | Permissions | 2.5-C12 | 2.5-S03 | official term only (agent-written, caveated) | Q1396, Q1397 | Q1425 |
| 2.5-T05 | Application allow list | 2.5-C03 | 2.5-S01 | official term only (agent-written, caveated) | Q1378, Q1379 | Q1416 |
| 2.5-T06 | Isolation | 2.5-C04 | 2.5-S01 | official term only (agent-written, caveated) | Q1380, Q1381 | Q1417 |
| 2.5-T07 | Patching | 2.5-C05 | 2.5-S01 | official term only (agent-written, caveated) | Q1382, Q1383 | Q1418 |
| 2.5-T08 | Encryption | 2.5-C06 | 2.5-S02 | official term only (agent-written, caveated) | Q1384, Q1385 | Q1419 |
| 2.5-T09 | Monitoring | 2.5-C07 | 2.5-S02 | official term only (agent-written, caveated) | Q1386, Q1387 | Q1420 |
| 2.5-T10 | Least privilege | 2.5-C08 | 2.5-S02 | primary source | Q1388, Q1389 | Q1421 |
| 2.5-T11 | Configuration enforcement | 2.5-C09 | 2.5-S02 | official term only (agent-written, caveated) | Q1390, Q1391 | Q1422 |
| 2.5-T12 | Decommissioning | 2.5-C10 | 2.5-S02 | official term only (agent-written, caveated) | Q1392, Q1393 | Q1423 |
| 2.5-T13 | Hardening techniques | 2.5-C20 | 2.5-S05 | official term only (agent-written, caveated) | Q1412, Q1413 | Q1433 |
| 2.5-T14 | Encryption | 2.5-C13 | 2.5-S04 | official term only (agent-written, caveated) | Q1398, Q1399 | Q1426 |
| 2.5-T15 | Installation of endpoint protection | 2.5-C14 | 2.5-S04 | official term only (agent-written, caveated) | Q1400, Q1401 | Q1427 |
| 2.5-T16 | Host-based firewall | 2.5-C15 | 2.5-S04 | official term only (agent-written, caveated) | Q1402, Q1403 | Q1428 |
| 2.5-T17 | Host-based intrusion prevention system (HIPS) | 2.5-C16 | 2.5-S04 | official term only (agent-written, caveated) | Q1404, Q1405 | Q1429 |
| 2.5-T18 | Disabling ports/protocols | 2.5-C17 | 2.5-S05 | official term only (agent-written, caveated) | Q1406, Q1407 | Q1430 |
| 2.5-T19 | Default password changes | 2.5-C18 | 2.5-S05 | official term only (agent-written, caveated) | Q1408, Q1409 | Q1431 |
| 2.5-T20 | Removal of unnecessary software | 2.5-C19 | 2.5-S05 | official term only (agent-written, caveated) | Q1410, Q1411 | Q1432 |

## Totals

- 20 concepts in 5 sections. 1 diagrams, 6 comparisons, 2 worked examples, 2 classification exercises.
- 40 scenario-based assessment questions (Q1374–Q1413). Difficulty: {'medium': 36, 'hard': 4}. Answer positions: {1: 10, 2: 10, 3: 10, 4: 10}.
- 20 knowledge checks (Q1414–Q1433), one per concept, never used in assessments.
- Definition basis: 1 primary source, 19 agent-written (named in the module caveats).
- Primary technical references: nist-least-privilege, nist-acl, nist-tls.

## Review

1. **Author self-review**, plus automated guards. Scenarios were kept distinct from Domain 4 and from 2.2/2.4; checks are term-style; option lengths were rebalanced.
2. **Independent review.** The reviewer verified the least-privilege CNSSI quote and sampled the Domain 4 banks for duplication. It found the content technically sound across all 20 concepts, coverage complete, and every key defensible, with one must-fix: a caveat miscount (17 versus 19 agent-written terms). Verdict: ready for L3 after that fix.

Fixes applied:
- Caveat count corrected to 19.
- "Isolated zones" changed to "separate zones" so segmentation is not confused with isolation; filler distractors in two items replaced; three selection cues reworded where the stem had no superlative.

Residual points:
- This objective overlaps Domain 4 (hardening, enterprise capabilities, access control); the overlap is disclosed and the items are framed around the purpose of each mitigation.
- The set is foundational by design for an "explain the purpose" objective.
- 19 of 20 definitions are agent-written (least privilege is primary-source).
- No human expert review.

