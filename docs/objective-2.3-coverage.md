# Objective 2.3 coverage checklist (complete, 2026-11-06)

Objective 2.3: *Explain various types of vulnerabilities*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_2_3.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 2.3-T01 | **Application** (heading) | taught through its children | - | - | - | - |
| 2.3-T02 | Memory injection | 2.3-C01 | 2.3-S01 | official term only (agent-written, caveated) | Q1185, Q1186 | Q1231 |
| 2.3-T03 | Buffer overflow | 2.3-C02 | 2.3-S01 | primary source | Q1187, Q1188 | Q1232 |
| 2.3-T04 | Race conditions | 2.3-C03 | 2.3-S01 | official term only (agent-written, caveated) | Q1189, Q1190 | Q1233 |
| 2.3-T05 | Time-of-check (TOC) | 2.3-C04 | 2.3-S01b | official term only (agent-written, caveated) | Q1191, Q1192 | Q1234 |
| 2.3-T06 | Time-of-use (TOU) | 2.3-C05 | 2.3-S01b | official term only (agent-written, caveated) | Q1193, Q1194 | Q1235 |
| 2.3-T07 | Malicious update | 2.3-C06 | 2.3-S01b | official term only (agent-written, caveated) | Q1195, Q1196 | Q1236 |
| 2.3-T08 | Operating system (OS)-based | 2.3-C07 | 2.3-S02 | official term only (agent-written, caveated) | Q1197, Q1198 | Q1237 |
| 2.3-T09 | **Web-based** (heading) | taught through its children | - | - | - | - |
| 2.3-T10 | Structured Query Language injection (SQLi) | 2.3-C09 | 2.3-S03 | primary source | Q1201, Q1202 | Q1239 |
| 2.3-T11 | Cross-site scripting (XSS) | 2.3-C10 | 2.3-S03 | primary source | Q1203, Q1204 | Q1240 |
| 2.3-T12 | **Hardware** (heading) | taught through its children | - | - | - | - |
| 2.3-T13 | Firmware | 2.3-C11 | 2.3-S04 | primary source | Q1205, Q1206 | Q1241 |
| 2.3-T14 | End-of-life | 2.3-C12 | 2.3-S04 | official term only (agent-written, caveated) | Q1207, Q1208 | Q1242 |
| 2.3-T15 | Legacy | 2.3-C13 | 2.3-S04 | official term only (agent-written, caveated) | Q1209, Q1210 | Q1243 |
| 2.3-T16 | **Virtualization** (heading) | taught through its children | - | - | - | - |
| 2.3-T17 | Virtual machine (VM) escape | 2.3-C14 | 2.3-S05 | official term only (agent-written, caveated) | Q1211, Q1212 | Q1244 |
| 2.3-T18 | Resource reuse | 2.3-C15 | 2.3-S05 | official term only (agent-written, caveated) | Q1213, Q1214 | Q1245 |
| 2.3-T19 | Cloud-specific | 2.3-C08 | 2.3-S02 | official term only (agent-written, caveated) | Q1199, Q1200 | Q1238 |
| 2.3-T20 | **Supply chain** (heading) | taught through its children | - | - | - | - |
| 2.3-T21 | Service provider | 2.3-C16 | 2.3-S06 | official term only (agent-written, caveated) | Q1215, Q1216 | Q1246 |
| 2.3-T22 | Hardware provider | 2.3-C17 | 2.3-S06 | official term only (agent-written, caveated) | Q1217, Q1218 | Q1247 |
| 2.3-T23 | Software provider | 2.3-C18 | 2.3-S06 | official term only (agent-written, caveated) | Q1219, Q1220 | Q1248 |
| 2.3-T24 | Cryptographic | 2.3-C19 | 2.3-S07 | official term only (agent-written, caveated) | Q1221, Q1222 | Q1249 |
| 2.3-T25 | Misconfiguration | 2.3-C20 | 2.3-S07 | primary source | Q1223, Q1224 | Q1250 |
| 2.3-T26 | **Mobile device** (heading) | taught through its children | - | - | - | - |
| 2.3-T27 | Side loading | 2.3-C22 | 2.3-S08 | official term only (agent-written, caveated) | Q1227, Q1228 | Q1252 |
| 2.3-T28 | Jailbreaking | 2.3-C23 | 2.3-S08 | official term only (agent-written, caveated) | Q1229, Q1230 | Q1253 |
| 2.3-T29 | Zero-day | 2.3-C21 | 2.3-S07 | primary source | Q1225, Q1226 | Q1251 |

## Totals

- 23 concepts in 9 sections. 1 diagrams, 6 comparisons, 2 worked examples, 2 classification exercises.
- 46 scenario-based assessment questions (Q1185–Q1230). Difficulty: {'medium': 35, 'hard': 11}. Answer positions: {1: 11, 2: 12, 3: 11, 4: 12}.
- 23 knowledge checks (Q1231–Q1253), one per concept, never used in assessments.
- Definition basis: 6 primary source, 17 agent-written (named in the module caveats).
- Primary technical references: nist-vulnerability, nist-buffer-overflow, nist-sqli, nist-xss, nist-firmware, nist-misconfiguration, nist-zero-day.

## Review

1. **Author self-review**, plus automated guards. Knowledge checks use short term-style options to keep option lengths balanced.
2. **Independent review.** The reviewer fetched all six cited NIST glossary pages and confirmed the quotes. It found no technical errors and no wrong or ambiguous answer keys, and coverage was complete. The defects were question-quality issues:
   - Three stems echoed their key's category word.
   - Four lesson exercise items nearly duplicated assessment scenarios.
   - Some "why" items had absolutes only in distractors, and four items were over-rated hard.
   All were fixed. The reviewer judged 2.3 ready for L3 after these fixes.

Residual points:
- C21 quotes NIST's "zero-day attack" definition for the zero-day vulnerability concept, attributed as such.
- 17 definitions are agent-written.
- No human expert review.

