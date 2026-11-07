# Objective 4.7 coverage checklist (complete, 2026-11-06)

Objective 4.7: *Explain the importance of automation and orchestration related to secure operations.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_4_7.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 4.7-T01 | **Use cases of automation and scripting** (heading) | taught through its children | - | - | - | - |
| 4.7-T02 | User provisioning | 4.7-C01 | 4.7-S01 | official term only (agent-written, caveated) | Q0573, Q0574 | Q0615 |
| 4.7-T03 | Resource provisioning | 4.7-C02 | 4.7-S01 | official term only (agent-written, caveated) | Q0575, Q0576 | Q0616 |
| 4.7-T04 | Guard rails | 4.7-C03 | 4.7-S01 | official term only (agent-written, caveated) | Q0577, Q0578 | Q0617 |
| 4.7-T05 | Security groups | 4.7-C04 | 4.7-S01 | official term only (agent-written, caveated) | Q0579, Q0580 | Q0618 |
| 4.7-T06 | Ticket creation | 4.7-C05 | 4.7-S02 | official term only (agent-written, caveated) | Q0581, Q0582 | Q0619 |
| 4.7-T07 | Escalation | 4.7-C06 | 4.7-S02 | official term only (agent-written, caveated) | Q0583, Q0584 | Q0620 |
| 4.7-T08 | Enabling/disabling services and access | 4.7-C07 | 4.7-S02 | official term only (agent-written, caveated) | Q0585, Q0586 | Q0621 |
| 4.7-T09 | Continuous integration and testing | 4.7-C08 | 4.7-S03 | official term only (agent-written, caveated) | Q0587, Q0588 | Q0622 |
| 4.7-T10 | Integrations and Application programming interfaces (APIs) | 4.7-C09 | 4.7-S03 | primary source | Q0589, Q0590 | Q0623 |
| 4.7-T11 | **Benefits** (heading) | taught through its children | - | - | - | - |
| 4.7-T12 | Efficiency/time saving | 4.7-C10 | 4.7-S04 | official term only (agent-written, caveated) | Q0591, Q0592 | Q0624 |
| 4.7-T13 | Enforcing baselines | 4.7-C11 | 4.7-S04 | primary source | Q0593, Q0594 | Q0625 |
| 4.7-T14 | Standard infrastructure configurations | 4.7-C12 | 4.7-S04 | official term only (agent-written, caveated) | Q0595, Q0596 | Q0626 |
| 4.7-T15 | Scaling in a secure manner | 4.7-C13 | 4.7-S04 | official term only (agent-written, caveated) | Q0597, Q0598 | Q0627 |
| 4.7-T16 | Employee retention | 4.7-C14 | 4.7-S05 | official term only (agent-written, caveated) | Q0599, Q0600 | Q0628 |
| 4.7-T17 | Reaction time | 4.7-C15 | 4.7-S05 | official term only (agent-written, caveated) | Q0601, Q0602 | Q0629 |
| 4.7-T18 | Workforce multiplier | 4.7-C16 | 4.7-S05 | official term only (agent-written, caveated) | Q0603, Q0604 | Q0630 |
| 4.7-T19 | **Other considerations** (heading) | taught through its children | - | - | - | - |
| 4.7-T20 | Complexity | 4.7-C17 | 4.7-S06 | official term only (agent-written, caveated) | Q0605, Q0606 | Q0631 |
| 4.7-T21 | Cost | 4.7-C18 | 4.7-S06 | official term only (agent-written, caveated) | Q0607, Q0608 | Q0632 |
| 4.7-T22 | Single point of failure | 4.7-C19 | 4.7-S06 | official term only (agent-written, caveated) | Q0609, Q0610 | Q0633 |
| 4.7-T23 | Technical debt | 4.7-C20 | 4.7-S06 | official term only (agent-written, caveated) | Q0611, Q0612 | Q0634 |
| 4.7-T24 | Ongoing supportability | 4.7-C21 | 4.7-S06 | official term only (agent-written, caveated) | Q0613, Q0614 | Q0635 |

## Totals

- 21 concepts in 6 sections. 2 diagrams, 6 comparisons, 2 worked examples, 2 classification exercises.
- 42 scenario-based assessment questions (Q0573–Q0614). Difficulty: {'medium': 35, 'easy': 6, 'hard': 1}. Answer positions: {1: 12, 2: 11, 3: 11, 4: 8}.
- 21 knowledge checks (Q0615–Q0635), one per concept, never used in assessments.
- Definition basis: 2 primary source, 19 agent-written (named in the module caveats).
- Primary technical references: nist-api, nist-orchestration, nist-baseline-configuration, nist-sp800-204c, nist-sp800-218.

## Review

1. **Author self-review**, plus automated guards. Length cues were rebalanced, and the near-copy and reversed-copy tests caught several echoes before review.
2. **Independent pass 1.** A read-only reviewer verified the NIST sources. 7 defect groups were found, all fixed. The main one: benefit and consideration questions could be answered from the category word alone, because only one option was ever a benefit. The 11 affected items were rewritten with same-category distractors (for example efficiency versus workforce multiplier) and a discriminating fact in each stem. Lesson give-aways were also generalized, with a principle-level safeguards comparison added.
3. **Verification pass.** Six rewritten items were clean. Four needed a MOST cue; the EX02 complexity item and two absolute distractors were fixed. Verdict: ready for L3 once fixed.

Residual points:
- Only one assessment item is rated hard.
- The identity-group meaning of security groups is mentioned only in passing.
- 19 definitions are agent-written.
- No human expert review.

