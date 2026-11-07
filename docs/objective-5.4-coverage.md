# Objective 5.4 coverage checklist (complete, 2026-11-06)

Objective 5.4: *Summarize elements of effective security compliance.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_5_4.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 5.4-T01 | **Compliance reporting** (heading) | taught through its children | - | - | - | - |
| 5.4-T02 | Internal | 5.4-C01 | 5.4-S01 | official term only (agent-written, caveated) | Q1701, Q1702 | Q1743 |
| 5.4-T03 | External | 5.4-C02 | 5.4-S01 | official term only (agent-written, caveated) | Q1703, Q1704 | Q1744 |
| 5.4-T04 | **Consequences of non-compliance** (heading) | taught through its children | - | - | - | - |
| 5.4-T05 | Fines | 5.4-C03 | 5.4-S02 | official term only (agent-written, caveated) | Q1705, Q1706 | Q1745 |
| 5.4-T06 | Sanctions | 5.4-C04 | 5.4-S02 | official term only (agent-written, caveated) | Q1707, Q1708 | Q1746 |
| 5.4-T07 | Reputational damage | 5.4-C05 | 5.4-S02 | official term only (agent-written, caveated) | Q1709, Q1710 | Q1747 |
| 5.4-T08 | Loss of license | 5.4-C06 | 5.4-S02 | official term only (agent-written, caveated) | Q1711, Q1712 | Q1748 |
| 5.4-T09 | Contractual impacts | 5.4-C07 | 5.4-S02 | official term only (agent-written, caveated) | Q1713, Q1714 | Q1749 |
| 5.4-T10 | Compliance monitoring | 5.4-C20 | 5.4-S03 | official term only (agent-written, caveated) | Q1723, Q1724 | Q1754 |
| 5.4-T11 | Due diligence/care | 5.4-C08 | 5.4-S03 | official term only (agent-written, caveated) | Q1715, Q1716 | Q1750 |
| 5.4-T12 | Attestation and acknowledgement | 5.4-C09 | 5.4-S03 | official term only (agent-written, caveated) | Q1717, Q1718 | Q1751 |
| 5.4-T13 | Internal and external | 5.4-C10 | 5.4-S03 | official term only (agent-written, caveated) | Q1719, Q1720 | Q1752 |
| 5.4-T14 | Automation | 5.4-C11 | 5.4-S03 | official term only (agent-written, caveated) | Q1721, Q1722 | Q1753 |
| 5.4-T15 | Privacy | 5.4-C21 | 5.4-S06 | official term only (agent-written, caveated) | Q1741, Q1742 | Q1763 |
| 5.4-T16 | **Legal implications** (heading) | taught through its children | - | - | - | - |
| 5.4-T17 | Local/regional | 5.4-C12 | 5.4-S04 | official term only (agent-written, caveated) | Q1725, Q1726 | Q1755 |
| 5.4-T18 | National | 5.4-C13 | 5.4-S04 | official term only (agent-written, caveated) | Q1727, Q1728 | Q1756 |
| 5.4-T19 | Global | 5.4-C14 | 5.4-S04 | official term only (agent-written, caveated) | Q1729, Q1730 | Q1757 |
| 5.4-T20 | Data subject | 5.4-C15 | 5.4-S05 | official term only (agent-written, caveated) | Q1731, Q1732 | Q1758 |
| 5.4-T21 | Controller vs. processor | 5.4-C16 | 5.4-S05 | official term only (agent-written, caveated) | Q1733, Q1734 | Q1759 |
| 5.4-T22 | Ownership | 5.4-C17 | 5.4-S05 | official term only (agent-written, caveated) | Q1735, Q1736 | Q1760 |
| 5.4-T23 | Data inventory and retention | 5.4-C18 | 5.4-S06 | official term only (agent-written, caveated) | Q1737, Q1738 | Q1761 |
| 5.4-T24 | Right to be forgotten | 5.4-C19 | 5.4-S06 | official term only (agent-written, caveated) | Q1739, Q1740 | Q1762 |

## Totals

- 21 concepts in 6 sections. 2 diagrams, 5 comparisons, 2 worked examples, 2 classification exercises.
- 42 scenario-based assessment questions (Q1701–Q1742). Difficulty: {'medium': 42}. Answer positions: {1: 11, 2: 11, 3: 10, 4: 10}.
- 21 knowledge checks (Q1743–Q1763), one per concept, never used in assessments.
- Definition basis: 0 primary source, 21 agent-written (named in the module caveats).
- Primary technical references: .

## Review and verification notes

- **Scope.** All 21 official 5.4 concepts are taught and each is assessed by exactly two original scenario questions (Q1701–Q1742, 42 items) with one knowledge check per concept (Q1743–Q1763, 21 items). The two pools are kept separate.
- **Privacy roles and consequences.** The controller-versus-processor roles, the data subject and data ownership, and the consequences of non-compliance (fines, sanctions, reputational damage, loss of license, contractual impacts) were checked for correct, non-swapped use across the lesson, diagrams, worked examples and all 63 questions.
- **Automated checks.** The full `unittest` suite (476 tests) and the web UI tests pass. Answer-position, length-rank and longest/shortest-key give-away guards pass for both pools; duplicate-prompt and answer-key integrity checks pass; knowledge checks are confirmed not to be near- or reversed-copies of the assessments, and lesson examples/exercises are independent of the concept's assessment questions.
- **Independent agent review (L3).** A separate read-only reviewer agent checked all 63 questions and the lesson content against the official outline and found **no confirmed technical or answer-key errors**; controller/processor, data subject/ownership, fine/sanction and every consequence were correctly keyed, and the right to be forgotten is correctly presented as conditional. Its suggestions were applied: a stray concept id on the "Privacy vs security" comparison was corrected, and two implausible absolute-word distractors (Q1714, Q1706) were replaced with plausible near-misses.
- **Known limitations.** Definitions are AI-written from common compliance and privacy usage; **no primary glossary was fetched**, so they are recorded as `official_term_only` and named in the module caveats. The controller/processor roles and the right to be forgotten follow the GDPR-popularized general sense; exact legal definitions, conditions and exceptions vary by law and jurisdiction. L3 = independent AI-agent review, **not** human/SME verification.

