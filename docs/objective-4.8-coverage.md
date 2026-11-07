# Objective 4.8 coverage checklist (complete, 2026-11-06)

Objective 4.8: *Explain appropriate incident response activities.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`. Module `src/security_plus_engine/data/curriculum/objective_4_8.json`, scope `complete`, status `independent_agent_reviewed` (L3 = independent AI-agent review, **not** human/SME verification).

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 4.8-T01 | Process | 4.8-C19 | 4.8-S01 | primary source | Q0380, Q0381 | Q0424 |
| 4.8-T02 | Preparation | 4.8-C01 | 4.8-S01 | official term only (agent-written, caveated) | Q0382, Q0383 | Q0425 |
| 4.8-T03 | Detection | 4.8-C02 | 4.8-S02 | official term only (agent-written, caveated) | Q0386, Q0387 | Q0427 |
| 4.8-T04 | Analysis | 4.8-C03 | 4.8-S02 | official term only (agent-written, caveated) | Q0388, Q0389, Q0390 | Q0428 |
| 4.8-T05 | Containment | 4.8-C04 | 4.8-S03 | official term only (agent-written, caveated) | Q0393, Q0394, Q0395 | Q0430 |
| 4.8-T06 | Eradication | 4.8-C05 | 4.8-S03 | official term only (agent-written, caveated) | Q0396, Q0397 | Q0431 |
| 4.8-T07 | Recovery | 4.8-C06 | 4.8-S03 | official term only (agent-written, caveated) | Q0398, Q0399 | Q0432 |
| 4.8-T08 | Lessons learned | 4.8-C07 | 4.8-S04 | official term only (agent-written, caveated) | Q0400, Q0401 | Q0433 |
| 4.8-T09 | Training | 4.8-C08 | 4.8-S01 | official term only (agent-written, caveated) | Q0384, Q0385 | Q0426 |
| 4.8-T10 | **Testing** (heading) | taught through its children | - | - | - | - |
| 4.8-T11 | Tabletop exercise | 4.8-C09 | 4.8-S04 | primary source | Q0404, Q0405 | Q0435 |
| 4.8-T12 | Simulation | 4.8-C10 | 4.8-S04 | official term only (agent-written, caveated) | Q0406, Q0407 | Q0436 |
| 4.8-T13 | Root cause analysis | 4.8-C11 | 4.8-S04 | primary source | Q0402, Q0403 | Q0434 |
| 4.8-T14 | Threat hunting | 4.8-C12 | 4.8-S02 | official term only (agent-written, caveated) | Q0391, Q0392 | Q0429 |
| 4.8-T15 | Digital forensics | 4.8-C20 | 4.8-S05 | primary source | Q0408, Q0409 | Q0437 |
| 4.8-T16 | Legal hold | 4.8-C13 | 4.8-S05 | official term only (agent-written, caveated) | Q0410, Q0411 | Q0438 |
| 4.8-T17 | Chain of custody | 4.8-C14 | 4.8-S06 | primary source | Q0417, Q0418, Q0419 | Q0441 |
| 4.8-T18 | Acquisition | 4.8-C15 | 4.8-S05 | primary source | Q0414, Q0415, Q0416 | Q0440 |
| 4.8-T19 | Reporting | 4.8-C16 | 4.8-S06 | official term only (agent-written, caveated) | Q0420, Q0421 | Q0442 |
| 4.8-T20 | Preservation | 4.8-C17 | 4.8-S05 | official term only (agent-written, caveated) | Q0412, Q0413 | Q0439 |
| 4.8-T21 | E-discovery | 4.8-C18 | 4.8-S06 | official term only (agent-written, caveated) | Q0422, Q0423 | Q0443 |

## Totals

- 20 concepts in 6 sections. 2 diagrams, 5 comparisons, 3 worked examples, 3 classification exercises.
- 44 scenario-based assessment questions (Q0380–Q0423). Difficulty: {'medium': 34, 'easy': 7, 'hard': 3}. Answer positions: {1: 11, 2: 12, 3: 11, 4: 10}.
- 20 knowledge checks (Q0424–Q0443), one per concept, never used in assessments.
- Definition basis: 6 primary source, 14 agent-written (named in the module caveats).
- Primary technical references: nist-incident-response, nist-incident, nist-recovery, nist-root-cause-analysis, nist-sp800-84, nist-digital-forensics, nist-acquisition, nist-chain-of-custody.

## Review

1. **Author self-review**, plus automated guards. The content-independence and near-copy tests caught 13 lesson examples and 2 knowledge-check stems that echoed assessments; they were rewritten. The length cue was rebalanced: the key had been longest in 82% of items, and is now evenly spread across rank 10/13/10/11.
2. **Independent pass 1.** A read-only reviewer fetched 10 NIST glossary pages, the SP 800-61 Rev. 2 and Rev. 3 pages, and RFC 3227. It found no wrong key and no leftover option text. 5 defects, all fixed:
   - inflated difficulty labels
   - lesson passages restating six assessment scenarios
   - no NEXT-step assessment: Q0396 and Q0398 now ask what comes NEXT
   - one mismatched rationale (Q0400)
   - Recovery was over-labelled as primary-sourced
3. **Verification pass.** All 5 fixes were confirmed. Two exam cues still echoed questions; they were reworded, along with two optional cues.

Residual points:
- IOC, sandboxing, jump kit, time normalization, and short- versus long-term containment are taught or relevant but not separately assessed.
- Only 3 of 44 assessment items are genuinely hard.
- The seven-phase model follows the CompTIA outline. NIST SP 800-61 Rev. 3 (April 2025) uses CSF 2.0 functions instead, which is disclosed in the caveats.
- 14 definitions are agent-written.
- No human expert review.

