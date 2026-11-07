# Objective 1.3 coverage checklist: change management (2026-11-06)

Objective 1.3: *Explain the importance of change management processes and the impact to security.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, PDF page 5. The 21 items are the agent transcription in `docs/sources/sy0-701-v5-objectives.tsv` (checksum-verified PDF, 2026-11-05). The blueprint has 18 concepts (1.3-C01 to C18). Every official item maps to exactly one concept, and the three headings are taught through their children.

## Official requirements: what is taught and assessed

| Official item | Text (v5.0 p.5) | Concept | Lesson section | Definition basis | Assessment questions | Knowledge check |
|---|---|---|---|---|---|---|
| 1.3-T01 | **Business processes impacting security operation** (heading) | taught through its children | - | - | - | - |
| 1.3-T02 | Approval process | 1.3-C01 | 1.3-S01 | NIST primary source | Q0184, Q0185, Q0186 | Q0224 |
| 1.3-T03 | Ownership | 1.3-C02 | 1.3-S01 | official term only (agent-written, caveated) | Q0187, Q0188 | Q0225 |
| 1.3-T04 | Stakeholders | 1.3-C03 | 1.3-S01 | NIST primary source | Q0189, Q0190 | Q0226 |
| 1.3-T05 | Impact analysis | 1.3-C04 | 1.3-S02 | NIST primary source | Q0191, Q0192 | Q0227 |
| 1.3-T06 | Test results | 1.3-C05 | 1.3-S02 | official term only (agent-written, caveated) | Q0193, Q0194, Q0195 | Q0228 |
| 1.3-T07 | Backout plan | 1.3-C06 | 1.3-S03 | official term only (agent-written, caveated) | Q0196, Q0197, Q0198 | Q0229 |
| 1.3-T08 | Maintenance window | 1.3-C07 | 1.3-S03 | official term only (agent-written, caveated) | Q0199, Q0200 | Q0230 |
| 1.3-T09 | Standard operating procedure | 1.3-C08 | 1.3-S03 | official term only (agent-written, caveated) | Q0201, Q0202 | Q0231 |
| 1.3-T10 | **Technical implications** (heading) | taught through its children | - | - | - | - |
| 1.3-T11 | Allow lists/deny lists | 1.3-C09 | 1.3-S04 | NIST primary source | Q0203, Q0204, Q0205 | Q0232 |
| 1.3-T12 | Restricted activities | 1.3-C10 | 1.3-S04 | official term only (agent-written, caveated) | Q0206, Q0207 | Q0233 |
| 1.3-T13 | Downtime | 1.3-C11 | 1.3-S05 | official term only (agent-written, caveated) | Q0208, Q0209 | Q0234 |
| 1.3-T14 | Service restart | 1.3-C12 | 1.3-S05 | official term only (agent-written, caveated) | Q0210, Q0211 | Q0235 |
| 1.3-T15 | Application restart | 1.3-C13 | 1.3-S05 | official term only (agent-written, caveated) | Q0212, Q0213 | Q0236 |
| 1.3-T16 | Legacy applications | 1.3-C14 | 1.3-S06 | official term only (agent-written, caveated) | Q0214, Q0215 | Q0237 |
| 1.3-T17 | Dependencies | 1.3-C15 | 1.3-S06 | official term only (agent-written, caveated) | Q0216, Q0217 | Q0238 |
| 1.3-T18 | **Documentation** (heading) | taught through its children | - | - | - | - |
| 1.3-T19 | Updating diagrams | 1.3-C16 | 1.3-S07 | official term only (agent-written, caveated) | Q0218, Q0219 | Q0239 |
| 1.3-T20 | Updating policies/procedures | 1.3-C17 | 1.3-S07 | official term only (agent-written, caveated) | Q0220, Q0221 | Q0240 |
| 1.3-T21 | Version control | 1.3-C18 | 1.3-S07 | official term only (agent-written, caveated) | Q0222, Q0223 | Q0241 |

Totals:
- **18/18 concepts** taught in 7 lesson sections, each with one knowledge check (**18 knowledge checks**, Q0224–Q0241).
- **21/21 official items** taught and assessed. This is checked by `tests/test_objective_1_3_curriculum.py` against the coverage matrix.
- **40 assessment questions** (Q0184–Q0223), 2–3 per concept:
  - all 40 scenario-based
  - 15 hard, 22 medium, 3 easy (labels revised after independent review)

## Supplemental material (not official 1.3 text)

These help learners but are not listed in the official objective. The lesson labels them supplemental or states them as interpretation:

- Change types: normal, emergency and pre-approved/standard. These are IT service management practice, taught in a comparison titled "(supplemental)".
- The term "change advisory board (CAB)". CompTIA study usage. The fetched NIST source says "configuration control board" or "change control board".
- "Request for change (RFC)", change freeze and rolling (redundant) deployments, used as examples.
- Interpretations of terms the objectives don't define: restricted activities (out-of-scope or prohibited actions), service restart versus application restart, and ownership versus implementer.
- Blueprint "keywords" are generated study aids, not official text.

## Sources and definition basis

- Fetched 2026-11-06 and cited as primary sources:
  - NIST CSRC glossary: configuration control board, security impact analysis, stakeholder, allowlist, baseline configuration, configuration management
  - NIST SP 800-128 abstract
  - NIST SP 800-167 abstract
- These four concepts cite a NIST definition: approval process, stakeholders, impact analysis, allow lists (the deny-list half is common usage).
- The other 14 definitions are agent-written from common usage. Each is marked in the lesson and named in the module caveats.
- NIST returned 404 for change control, configuration change control, denylist, version control, regression testing, legacy system, standard operating procedure, maintenance window, dependency and downtime. The system owner page had no definition text.
- No books, commercial question banks or exam dumps were used. All questions are original.

## Review

**Status: L3, independent agent reviewed. This is not human/SME verification (L4).** The full record is in the module's `review` block.

1. **Author self-review.** Definitions were checked against the fetched NIST pages and the official item list. Interpretations are recorded as caveats.
2. **Independent review, pass 1.** A separate read-only reviewer agent, which did not author the content, checked all 58 questions, the lesson, both exercises and the NIST paraphrases (it fetched them itself). **No wrong or ambiguous answer keys.** It found 2 defects and about 17 improvements, all addressed:
   - The test-results definition contradicted its pilot examples.
   - Q0214's key needed a documented exception, not isolation alone.
   - The improvements covered supplemental labelling, difficulty labels (22 hard became 15), answers given away in stems, absolute words appearing only in distractors, and a reversed answer-length cue.
3. **Verification pass.** All fixes were confirmed, with no new defect. The remaining small items were fixed.
4. **Final check** of the rewritten Q0201, Q0241 and the C07 labels: OK.

Known residual points:
- In the knowledge checks, the correct option is often the second-longest (11 of 18). They are formative practice, but a learner could exploit this.
- A few knowledge checks can be answered from the wording of assessment keys. This is acceptable because the pools are separate.
- 14 of the 18 definitions are agent-written (see Sources).
- No human expert has reviewed this objective.
