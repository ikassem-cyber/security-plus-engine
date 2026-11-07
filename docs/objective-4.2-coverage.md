# Objective 4.2 coverage checklist (complete, 2026-11-06)

Objective 4.2: *Explain the security implications of proper hardware, software, and data asset management.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_4_2.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 4.2-T01 | Acquisition/procurement process | 4.2-C01 | 4.2-S01 | official term only (agent-written, caveated) | Q0541, Q0542 | Q0563 |
| 4.2-T02 | **Assignment/accounting** (heading) | taught through its children | - | - | - | - |
| 4.2-T03 | Ownership | 4.2-C02 | 4.2-S01 | primary source | Q0543, Q0544 | Q0564 |
| 4.2-T04 | Classification | 4.2-C03 | 4.2-S01 | official term only (agent-written, caveated) | Q0545, Q0546 | Q0565 |
| 4.2-T05 | **Monitoring/asset tracking** (heading) | taught through its children | - | - | - | - |
| 4.2-T06 | Inventory | 4.2-C04 | 4.2-S02 | primary source | Q0547, Q0548 | Q0566 |
| 4.2-T07 | Enumeration | 4.2-C05 | 4.2-S02 | official term only (agent-written, caveated) | Q0549, Q0550 | Q0567 |
| 4.2-T08 | Disposal/decommissioning | 4.2-C10 | 4.2-S03 | official term only (agent-written, caveated) | Q0551, Q0552 | Q0568 |
| 4.2-T09 | Sanitization | 4.2-C06 | 4.2-S03 | primary source | Q0553, Q0554, Q0555 | Q0569 |
| 4.2-T10 | Destruction | 4.2-C07 | 4.2-S03 | primary source | Q0556, Q0557 | Q0570 |
| 4.2-T11 | Certification | 4.2-C08 | 4.2-S03 | official term only (agent-written, caveated) | Q0558, Q0559 | Q0571 |
| 4.2-T12 | Data retention | 4.2-C09 | 4.2-S03 | official term only (agent-written, caveated) | Q0560, Q0561, Q0562 | Q0572 |

## Totals

- 10 concepts in 3 sections. 2 diagrams, 4 comparisons, 2 worked examples, 2 classification exercises.
- 22 scenario-based assessment questions (Q0541–Q0562). Difficulty: {'medium': 20, 'easy': 2}. Answer positions: {1: 6, 2: 5, 3: 6, 4: 5}.
- 10 knowledge checks (Q0563–Q0572), one per concept, never used in assessments.
- Definition basis: 4 primary source, 6 agent-written (named in the module caveats).
- Primary technical references: nist-sp800-88, nist-sanitization, nist-information-owner, nist-inventory, nist-security-categorization, nist-scrm.

## Review

1. **Author self-review**, plus automated guards. A near-copy example and a check-stem echo were fixed. The length cue was rebalanced, and absurd distractors were replaced with plausible ones before review.
2. **Independent pass 1.** A read-only reviewer fetched SP 800-88 Rev. 2 and 8 NIST glossary pages. All keys were correct. 5 defects, all fixed:
   - lesson text restating most scenarios
   - the degaussing and failed-drive error in C07
   - two rationale mismatches
   - a misattributed SP 800-88 quotation
3. **Verification pass.** Four short items remained (worked example, comparison line, C08/C09 wording, and a teaching gap for cloud decommissioning); all were fixed afterward. Verdict: ready for L3 once fixed.

Residual points:
- Asset tagging, check-in/out and license tracking are mentioned only in passing.
- The key is second-longest in 10 of 22 assessment items.
- 6 definitions are agent-written.
- No human expert review.

