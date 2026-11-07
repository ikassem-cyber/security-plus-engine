# Objective 5.6 coverage checklist (complete, 2026-11-06)

Objective 5.6: *Given a scenario, implement security awareness practices.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_5_6.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 5.6-T01 | Phishing | 5.6-C19 | 5.6-S01 | official term only (agent-written, caveated) | Q1854, Q1855 | Q1856 |
| 5.6-T02 | Campaigns | 5.6-C01 | 5.6-S01 | official term only (agent-written, caveated) | Q1818, Q1819 | Q1857 |
| 5.6-T03 | Recognizing a phishing attempt | 5.6-C02 | 5.6-S01 | official term only (agent-written, caveated) | Q1820, Q1821 | Q1858 |
| 5.6-T04 | Responding to reported suspicious messages | 5.6-C03 | 5.6-S01 | official term only (agent-written, caveated) | Q1822, Q1823 | Q1859 |
| 5.6-T05 | **Anomalous behavior recognition** (heading) | taught through its children | - | - | - | - |
| 5.6-T06 | Risky | 5.6-C04 | 5.6-S02 | official term only (agent-written, caveated) | Q1824, Q1825 | Q1860 |
| 5.6-T07 | Unexpected | 5.6-C05 | 5.6-S02 | official term only (agent-written, caveated) | Q1826, Q1827 | Q1861 |
| 5.6-T08 | Unintentional | 5.6-C06 | 5.6-S02 | official term only (agent-written, caveated) | Q1828, Q1829 | Q1862 |
| 5.6-T09 | **User guidance and training** (heading) | taught through its children | - | - | - | - |
| 5.6-T10 | Policy/handbooks | 5.6-C07 | 5.6-S03 | official term only (agent-written, caveated) | Q1830, Q1831 | Q1863 |
| 5.6-T11 | Situational awareness | 5.6-C08 | 5.6-S03 | official term only (agent-written, caveated) | Q1832, Q1833 | Q1864 |
| 5.6-T12 | Insider threat | 5.6-C09 | 5.6-S03 | official term only (agent-written, caveated) | Q1834, Q1835 | Q1865 |
| 5.6-T13 | Password management | 5.6-C10 | 5.6-S03 | official term only (agent-written, caveated) | Q1836, Q1837 | Q1866 |
| 5.6-T14 | Removable media and cables | 5.6-C11 | 5.6-S04 | official term only (agent-written, caveated) | Q1838, Q1839 | Q1867 |
| 5.6-T15 | Social engineering | 5.6-C12 | 5.6-S04 | official term only (agent-written, caveated) | Q1840, Q1841 | Q1868 |
| 5.6-T16 | Operational security | 5.6-C13 | 5.6-S04 | official term only (agent-written, caveated) | Q1842, Q1843 | Q1869 |
| 5.6-T17 | Hybrid/remote work environments | 5.6-C14 | 5.6-S04 | official term only (agent-written, caveated) | Q1844, Q1845 | Q1870 |
| 5.6-T18 | **Reporting and monitoring** (heading) | taught through its children | - | - | - | - |
| 5.6-T19 | Initial | 5.6-C15 | 5.6-S05 | official term only (agent-written, caveated) | Q1846, Q1847 | Q1871 |
| 5.6-T20 | Recurring | 5.6-C16 | 5.6-S05 | official term only (agent-written, caveated) | Q1848, Q1849 | Q1872 |
| 5.6-T21 | Development | 5.6-C17 | 5.6-S05 | official term only (agent-written, caveated) | Q1850, Q1851 | Q1873 |
| 5.6-T22 | Execution | 5.6-C18 | 5.6-S05 | official term only (agent-written, caveated) | Q1852, Q1853 | Q1874 |

## Totals

- 19 concepts in 5 sections. 2 diagrams, 5 comparisons, 2 worked examples, 2 classification exercises.
- 38 scenario-based assessment questions (Q1818–Q1855). Difficulty: {'medium': 38}. Answer positions: {1: 10, 2: 10, 3: 9, 4: 9}.
- 19 knowledge checks (Q1856–Q1874), one per concept, never used in assessments.
- Definition basis: 0 primary source, 19 agent-written (named in the module caveats).
- Primary technical references: .

## Review and verification notes

- **Scope.** All 19 official 5.6 concepts are taught and each is assessed by exactly two original scenario questions (Q1818–Q1855, 38 items) with one knowledge check per concept (Q1856–Q1874, 19 items). The two pools are kept separate.
- **Key distinctions.** The three anomalous-behavior categories (risky = a knowing choice, unexpected = out-of-baseline, unintentional = a mistake), phishing recognition/response/campaigns and variants (smishing, vishing), and the program phases (development vs execution; initial vs recurring reporting) were checked for correct, non-swapped use across the lesson and all 57 questions.
- **Automated checks.** The full `unittest` suite (476 tests) and the web UI tests pass. Answer-position, length-rank and longest/shortest-key give-away guards pass for both pools; duplicate-prompt and answer-key integrity checks pass; knowledge checks are not near- or reversed-copies of the assessments, and lesson examples/exercises are independent of the concept's assessment questions.
- **Independent agent review (L3).** A separate read-only reviewer agent checked all 57 questions and the lesson content against the official outline and found **no confirmed technical or answer-key errors**; every category and phase was correct and each key verified. Its suggestions were applied: a comparison missing a concept id was completed, and the Unintentional definition was reworded so it no longer opens with "Risky".
- **Known limitations.** Definitions are AI-written from common security-awareness usage; **no primary glossary was fetched**, so they are recorded as `official_term_only` and named in the module caveats. The risky/unexpected/unintentional categories can overlap in real cases. All scenarios are defensive awareness, not operational attack guidance. L3 = independent AI-agent review, **not** human/SME verification.

