# Objective 2.1 coverage checklist (complete, 2026-11-06)

Objective 2.1: *Compare and contrast common threat actors and motivations*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_2_1.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 2.1-T01 | **Threat actors** (heading) | taught through its children | - | - | - | - |
| 2.1-T02 | Nation-state | 2.1-C01 | 2.1-S01 | official term only (agent-written, caveated) | Q0004, Q0024, Q1038, Q1039 | Q1076 |
| 2.1-T03 | Unskilled attacker | 2.1-C02 | 2.1-S01 | official term only (agent-written, caveated) | Q0005, Q1040, Q1041 | Q1077 |
| 2.1-T04 | Hacktivist | 2.1-C03 | 2.1-S01 | official term only (agent-written, caveated) | Q0006, Q1042, Q1043 | Q1078 |
| 2.1-T05 | Insider threat | 2.1-C04 | 2.1-S02 | primary source | Q0007, Q0025, Q1044, Q1045 | Q1079 |
| 2.1-T06 | Organized crime | 2.1-C05 | 2.1-S02 | official term only (agent-written, caveated) | Q0008, Q1046, Q1047 | Q1080 |
| 2.1-T07 | Shadow IT | 2.1-C06 | 2.1-S02 | official term only (agent-written, caveated) | Q0009, Q0023, Q0031, Q1048, Q1049 | Q1081 |
| 2.1-T08 | **Attributes of actors** (heading) | taught through its children | - | - | - | - |
| 2.1-T09 | Internal/external | 2.1-C07 | 2.1-S03 | official term only (agent-written, caveated) | Q0014, Q0026, Q1050, Q1051 | Q1082 |
| 2.1-T10 | Resources/funding | 2.1-C08 | 2.1-S03 | official term only (agent-written, caveated) | Q0015, Q0033, Q1052, Q1053 | Q1083 |
| 2.1-T11 | Level of sophistication/capability | 2.1-C09 | 2.1-S03 | official term only (agent-written, caveated) | Q0016, Q0027, Q1054, Q1055 | Q1084 |
| 2.1-T12 | **Motivations** (heading) | taught through its children | - | - | - | - |
| 2.1-T13 | Data exfiltration | 2.1-C10 | 2.1-S04 | primary source | Q0010, Q1056, Q1057 | Q1085 |
| 2.1-T14 | Espionage | 2.1-C11 | 2.1-S04 | official term only (agent-written, caveated) | Q0011, Q0028, Q1058, Q1059 | Q1086 |
| 2.1-T15 | Service disruption | 2.1-C12 | 2.1-S05 | official term only (agent-written, caveated) | Q0017, Q1060, Q1061 | Q1089 |
| 2.1-T16 | Blackmail | 2.1-C13 | 2.1-S04 | official term only (agent-written, caveated) | Q0012, Q0029, Q1062, Q1063 | Q1087 |
| 2.1-T17 | Financial gain | 2.1-C14 | 2.1-S04 | official term only (agent-written, caveated) | Q0018, Q1064, Q1065 | Q1088 |
| 2.1-T18 | Philosophical/political beliefs | 2.1-C15 | 2.1-S05 | official term only (agent-written, caveated) | Q0019, Q0030, Q1066, Q1067 | Q1090 |
| 2.1-T19 | Ethical | 2.1-C16 | 2.1-S05 | official term only (agent-written, caveated) | Q0020, Q1068, Q1069 | Q1091 |
| 2.1-T20 | Revenge | 2.1-C17 | 2.1-S06 | official term only (agent-written, caveated) | Q0013, Q1070, Q1071 | Q1092 |
| 2.1-T21 | Disruption/chaos | 2.1-C18 | 2.1-S06 | official term only (agent-written, caveated) | Q0021, Q1072, Q1073 | Q1093 |
| 2.1-T22 | War | 2.1-C19 | 2.1-S06 | official term only (agent-written, caveated) | Q0022, Q0032, Q1074, Q1075 | Q1094 |

## Totals

- 19 concepts in 6 sections. 1 diagrams, 6 comparisons, 2 worked examples, 2 classification exercises.
- 38 scenario-based assessment questions (Q1038–Q1075). Difficulty: {'medium': 31, 'hard': 7}. Answer positions: {1: 5, 2: 4, 3: 15, 4: 14}.
- 19 knowledge checks (Q1076–Q1094), one per concept, never used in assessments.
- Definition basis: 2 primary source, 17 agent-written (named in the module caveats).
- Primary technical references: nist-threat-actor, nist-apt, nist-insider-threat, nist-exfiltration, nist-dos.

## Review

1. **Author self-review**, plus automated guards. The 30 original questions (Q0004–Q0033) are reused with option order and keys unchanged, so learner history remains valid.
2. **Independent pass 1.** The reviewer fetched the NIST insider-threat and exfiltration pages. No factual errors were found and every key was defensible. The module was not ready because of:
   - Eight near-duplicates between new and original items.
   - Two knowledge checks that copied assessment items, and one stem echo.
   - Absolutes and absurd distractors, in new and original items.
   - About ten lesson give-aways.
   - Exfiltration and service disruption framed against CompTIA's wording.
   - 18 over-rated hard items.
   All were fixed; original items were edited only in wording and difficulty.
3. **Verification pass.** The fixes were confirmed. Four remaining defects, two of them introduced by the fixes, were then fixed. Verdict: ready for L3 once they were done.

Residual points:
- Q0014 and Q0026 overlap but are kept because history refers to them.
- Some real-world claims are unsourced.
- 17 definitions are agent-written.
- No human expert review.

