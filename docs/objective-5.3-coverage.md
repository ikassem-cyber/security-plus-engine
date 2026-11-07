# Objective 5.3 coverage checklist (complete, 2026-11-06)

Objective 5.3: *Explain the processes associated with third-party risk assessment and management.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_5_3.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 5.3-T01 | Vendor assessment | 5.3-C18 | 5.3-S02 | official term only (agent-written, caveated) | Q1681, Q1682 | Q1688 |
| 5.3-T02 | Penetration testing | 5.3-C01 | 5.3-S01 | official term only (agent-written, caveated) | Q1647, Q1648 | Q1683 |
| 5.3-T03 | Right-to-audit clause | 5.3-C02 | 5.3-S01 | official term only (agent-written, caveated) | Q1649, Q1650 | Q1684 |
| 5.3-T04 | Evidence of internal audits | 5.3-C03 | 5.3-S01 | official term only (agent-written, caveated) | Q1651, Q1652 | Q1685 |
| 5.3-T05 | Independent assessments | 5.3-C04 | 5.3-S01 | official term only (agent-written, caveated) | Q1653, Q1654 | Q1686 |
| 5.3-T06 | Supply chain analysis | 5.3-C05 | 5.3-S01 | official term only (agent-written, caveated) | Q1655, Q1656 | Q1687 |
| 5.3-T07 | **Vendor selection** (heading) | taught through its children | - | - | - | - |
| 5.3-T08 | Due diligence | 5.3-C06 | 5.3-S02 | official term only (agent-written, caveated) | Q1657, Q1658 | Q1689 |
| 5.3-T09 | Conflict of interest | 5.3-C07 | 5.3-S02 | official term only (agent-written, caveated) | Q1659, Q1660 | Q1690 |
| 5.3-T10 | **Agreement types** (heading) | taught through its children | - | - | - | - |
| 5.3-T11 | Service-level agreement (SLA) | 5.3-C08 | 5.3-S03 | official term only (agent-written, caveated) | Q1661, Q1662 | Q1691 |
| 5.3-T12 | Memorandum of agreement (MOA) | 5.3-C09 | 5.3-S03 | official term only (agent-written, caveated) | Q1663, Q1664 | Q1692 |
| 5.3-T13 | Memorandum of understanding (MOU) | 5.3-C10 | 5.3-S03 | official term only (agent-written, caveated) | Q1665, Q1666 | Q1693 |
| 5.3-T14 | Master service agreement (MSA) | 5.3-C11 | 5.3-S03 | official term only (agent-written, caveated) | Q1667, Q1668 | Q1694 |
| 5.3-T15 | Work order (WO)/statement of work (SOW) | 5.3-C12 | 5.3-S04 | official term only (agent-written, caveated) | Q1669, Q1670 | Q1695 |
| 5.3-T16 | Non-disclosure agreement (NDA) | 5.3-C13 | 5.3-S04 | official term only (agent-written, caveated) | Q1671, Q1672 | Q1696 |
| 5.3-T17 | Business partners agreement (BPA) | 5.3-C14 | 5.3-S04 | official term only (agent-written, caveated) | Q1673, Q1674 | Q1697 |
| 5.3-T18 | Vendor monitoring | 5.3-C15 | 5.3-S05 | official term only (agent-written, caveated) | Q1675, Q1676 | Q1698 |
| 5.3-T19 | Questionnaires | 5.3-C16 | 5.3-S05 | official term only (agent-written, caveated) | Q1677, Q1678 | Q1699 |
| 5.3-T20 | Rules of engagement | 5.3-C17 | 5.3-S05 | official term only (agent-written, caveated) | Q1679, Q1680 | Q1700 |

## Totals

- 18 concepts in 5 sections. 2 diagrams, 5 comparisons, 2 worked examples, 2 classification exercises.
- 36 scenario-based assessment questions (Q1647–Q1682). Difficulty: {'medium': 36}. Answer positions: {1: 9, 2: 9, 3: 9, 4: 9}.
- 18 knowledge checks (Q1683–Q1700), one per concept, never used in assessments.
- Definition basis: 0 primary source, 18 agent-written (named in the module caveats).
- Primary technical references: .

## Review and verification notes

- **Scope.** All 18 official 5.3 concepts are taught and each is assessed by exactly two original scenario questions (Q1647–Q1682, 36 items) with one knowledge check per concept (Q1683–Q1700, 18 items). The two pools are kept separate.
- **Agreement types.** The seven agreement types (SLA, MOA, MOU, MSA, WO/SOW, NDA, BPA) were checked for consistent, non-swapped use across the lesson, diagrams, comparisons, worked examples and all 54 questions. Checks for these use the full agreement names as varied-length options (not three-letter acronym sets) so the answer is not given away by option length.
- **Automated checks.** The full `unittest` suite (476 tests) and the web UI tests pass. Answer-position, length-rank and longest/shortest-key give-away guards pass for both pools; duplicate-prompt and answer-key integrity checks pass; knowledge checks are confirmed not to be near- or reversed-copies of the assessment items, and lesson examples/exercises are independent of the concept's assessment questions.
- **Independent agent review (L3).** A separate read-only reviewer agent checked all 54 questions and the lesson content against the official outline and found **no confirmed technical or answer-key errors**; every agreement type was correctly defined and keyed, with no scenario matching a different agreement and no second-defensible answers. Its optional suggestions were applied: Q1656 was relabeled `hard`→`medium`, and one implausible absolute-word distractor in each of Q1654, Q1656, Q1676, Q1678 and Q1682 was replaced with a more tempting, plausible near-miss.
- **Known limitations.** Definitions are AI-written from common third-party-risk usage; **no primary glossary was fetched**, so they are recorded as `official_term_only` and named in the module caveats. The MOU-versus-MOA and MSA-versus-SOW distinctions are "commonly taught" and vary by jurisdiction and drafting. L3 = independent AI-agent review, **not** human/SME verification.

