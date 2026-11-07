# Objective 5.5 coverage checklist (complete, 2026-11-06)

Objective 5.5: *Explain types and purposes of audits and assessments.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_5_5.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 5.5-T01 | Attestation | 5.5-C01 | 5.5-S01 | official term only (agent-written, caveated) | Q1764, Q1765 | Q1800 |
| 5.5-T02 | **Internal** (heading) | taught through its children | - | - | - | - |
| 5.5-T03 | Compliance | 5.5-C02 | 5.5-S01 | official term only (agent-written, caveated) | Q1766, Q1767 | Q1801 |
| 5.5-T04 | Audit committee | 5.5-C03 | 5.5-S01 | official term only (agent-written, caveated) | Q1768, Q1769 | Q1802 |
| 5.5-T05 | Self-assessments | 5.5-C04 | 5.5-S01 | official term only (agent-written, caveated) | Q1770, Q1771 | Q1803 |
| 5.5-T06 | **External** (heading) | taught through its children | - | - | - | - |
| 5.5-T07 | Regulatory | 5.5-C05 | 5.5-S02 | official term only (agent-written, caveated) | Q1772, Q1773 | Q1804 |
| 5.5-T08 | Examinations | 5.5-C06 | 5.5-S02 | official term only (agent-written, caveated) | Q1774, Q1775 | Q1805 |
| 5.5-T09 | Assessment | 5.5-C07 | 5.5-S02 | official term only (agent-written, caveated) | Q1776, Q1777 | Q1806 |
| 5.5-T10 | Independent third-party audit | 5.5-C08 | 5.5-S02 | official term only (agent-written, caveated) | Q1778, Q1779 | Q1807 |
| 5.5-T11 | Penetration testing | 5.5-C18 | 5.5-S03 | official term only (agent-written, caveated) | Q1780, Q1781 | Q1808 |
| 5.5-T12 | Physical | 5.5-C09 | 5.5-S03 | official term only (agent-written, caveated) | Q1782, Q1783 | Q1809 |
| 5.5-T13 | Offensive | 5.5-C10 | 5.5-S03 | official term only (agent-written, caveated) | Q1784, Q1785 | Q1810 |
| 5.5-T14 | Defensive | 5.5-C11 | 5.5-S03 | official term only (agent-written, caveated) | Q1786, Q1787 | Q1811 |
| 5.5-T15 | Integrated | 5.5-C12 | 5.5-S03 | official term only (agent-written, caveated) | Q1788, Q1789 | Q1812 |
| 5.5-T16 | Known environment | 5.5-C13 | 5.5-S04 | official term only (agent-written, caveated) | Q1790, Q1791 | Q1813 |
| 5.5-T17 | Partially known environment | 5.5-C14 | 5.5-S04 | official term only (agent-written, caveated) | Q1792, Q1793 | Q1814 |
| 5.5-T18 | Unknown environment | 5.5-C15 | 5.5-S04 | official term only (agent-written, caveated) | Q1794, Q1795 | Q1815 |
| 5.5-T19 | **Reconnaissance** (heading) | taught through its children | - | - | - | - |
| 5.5-T20 | Passive | 5.5-C16 | 5.5-S05 | official term only (agent-written, caveated) | Q1796, Q1797 | Q1816 |
| 5.5-T21 | Active | 5.5-C17 | 5.5-S05 | official term only (agent-written, caveated) | Q1798, Q1799 | Q1817 |

## Totals

- 18 concepts in 5 sections. 2 diagrams, 5 comparisons, 2 worked examples, 2 classification exercises.
- 36 scenario-based assessment questions (Q1764–Q1799). Difficulty: {'medium': 36}. Answer positions: {1: 9, 2: 9, 3: 9, 4: 9}.
- 18 knowledge checks (Q1800–Q1817), one per concept, never used in assessments.
- Definition basis: 0 primary source, 18 agent-written (named in the module caveats).
- Primary technical references: .

## Review and verification notes

- **Scope.** All 18 official 5.5 concepts are taught and each is assessed by exactly two original scenario questions (Q1764–Q1799, 36 items) with one knowledge check per concept (Q1800–Q1817, 18 items). The two pools are kept separate.
- **Key mappings.** The team-role mapping (offensive = red, defensive = blue, integrated = purple), the knowledge-level mapping (known = white-box, partially known = gray-box, unknown = black-box) and the reconnaissance split (passive = no contact, active = interacts) were checked for correct, non-swapped use across the lesson, diagrams, worked examples and all 54 questions.
- **Automated checks.** The full `unittest` suite (476 tests) and the web UI tests pass. Answer-position, length-rank and longest/shortest-key give-away guards pass for both pools; duplicate-prompt and answer-key integrity checks pass; knowledge checks are confirmed not to be near- or reversed-copies of the assessments, and lesson examples/exercises are independent of the concept's assessment questions.
- **Independent agent review (L3).** A separate read-only reviewer agent checked all 54 questions and the lesson content against the official outline and found **no confirmed technical or answer-key errors**; every mapping was correct and each key verified correct and index-aligned. Its suggestions were applied: two comparisons missing a third concept id were completed, and two implausible absolute-word distractors (Q1797, Q1773) were replaced with plausible near-misses.
- **Known limitations.** Definitions are AI-written from common audit, assessment and penetration-testing usage; **no primary glossary was fetched**, so they are recorded as `official_term_only` and named in the module caveats. The red/blue/purple and white/gray/black-box labels are "commonly taught" and vary in emphasis across sources. All testing described is authorized and scoped; the module is defensive/educational, not operational attack guidance. L3 = independent AI-agent review, **not** human/SME verification.

