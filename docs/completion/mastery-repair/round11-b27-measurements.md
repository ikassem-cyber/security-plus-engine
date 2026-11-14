# B-27 / MODES10-01: measurements for the owner's decision (repair round 11, 2026-11-10)

PENDING OWNER DECISION (evidence-spec section 12). Measured by Claude Code (AI agent; not SME or human verification; not
independently verified). **Synthetic learners are scripted behaviour, not real learners**: these numbers describe how
the engine treats their histories, not learning outcomes.

## Question

A unit-mate's sure-correct answer exempts its OWN showings (its Adaptive showing, its answer row, the reveal rows that
name it) from revealing the unit to its siblings. Which mate answers may use that exemption?

| Rule | `evidence.EXEMPTION_RULE` | A mate answer exempts its own showings when it is ... |
|---|---|---|
| A (current, authorised) | `status_valid` | status-valid, "sure" and re-derived correct (it may itself be a revealed repeat) |
| B strict | `evidence` | ... and itself evidence (`use="evidence"`) |
| C key-honest (spec option C) | `key_honest` | ... and every non-own showing of its unit in the 7 days before it belongs to an EARLIER key-honest answer |
| E no exemption | `none` | never: any showing of another member within 7 days blocks (literal FA-03 + standard.md gate tests 3/4) |

All four are implemented behind the one predicate (round 11 C3, `evidence.unit_mate_revealed` / `_qualifies`), so the
owner's choice is a one-line change. On the real Adaptive page they give exactly the spec section 12 table
(`tests/test_round11_workflows.FamilyChainRuleOptionsTests`):

| Timeline (real Adaptive page, family FAM-D235-0004) | A | B | C | E |
|---|---|---|---|---|
| T1 guess A d0, sure B d6, sure C d7.5 (MODES10-01) | C accepted | blocked | blocked | blocked |
| T2 guess A d0, sure A d6, sure C d7.5 (U1) | C accepted | blocked | blocked | blocked |
| T3 honest: sure A d0, sure A d2, sure B d3 | accepted | **blocked** | accepted | **blocked** |
| T4 honest: sure A, sure B 2 min later | accepted | accepted | accepted | **blocked** |
| T5 honest recovery: guess A d0, sure B d8, sure C d9 | accepted | accepted | accepted | **blocked** |
| T6 control: sure A, unsure-correct B d1, sure C d2 | blocked | blocked | blocked | blocked |

## Method

- Histories: the 48 adaptive runs of the final validity run (`tools/mastery_validity_sim.py --keep-histories`):
  8 learners x the six adaptive objectives 1.1, 2.1, 3.3, 4.2, 4.9, 5.5, 14 days (transfer / improver 21; forgetter days
  1-10 and 61-70), 2 sittings a day x 20 answers. Every answer is PAGE-WRITTEN: the production writers
  (`ws.record_adaptive_showing` -> `adaptive_session.after_answer` -> `ws.record_attempt` with the judged timestamp ->
  `reveal_gate.question_feedback`) under a controlled clock in a temporary data dir, one Adaptive session per sitting.
- The histories were generated under rule A (selection depends on verdicts); every rule is then evaluated on the SAME
  files (`tools/round11_b27_measure.py`). This measures the rules on identical histories, not the histories each rule
  would produce.
- Honest learners: transfer (always right, "sure"), improver (accuracy rising 30 % -> 95 %, wrong answers "unsure"),
  forgetter (masters, then 50 % right after a 50-day break, always "sure"), definitions (right only on foundational
  items). Their correctness never depends on what was revealed. No-knowledge learners: memorizer, familiar,
  chain_memorizer (the MODES10-01 model: "sure" with the key only when the item's FAMILY was revealed, else a wrong
  guess), guesser.
- "Blocked" = accepted under A, not under the rule. "In-gap accepted" = accepted although a showing of the answer's unit
  (any member, any mode, never the answer's own) lies less than 7 days before it.

## Totals (48 runs)

Honest learners: 11,996 sure-correct answers in total.

| | A | B | C | E |
|---|---|---|---|---|
| honest: accepted sure-correct | 2,409 | 2,055 | 2,313 | 1,881 |
| honest: blocked vs A | - | **354** | **96** | **528** |
| ... transfer / improver / forgetter / definitions | - | 189 / 94 / 69 / 2 | **0 / 94 / 2 / 0** | 257 / 104 / 163 / 4 |
| honest: in-gap accepted | 528 | 174 | 432 | 0 |
| honest: demonstrated (concept, dimension) pairs | 483 | 399 | 420 | 351 |
| honest: demonstrated pairs lost vs A | - | 84 | 63 | 132 |
| honest: at_risk pairs (new at_risk vs A: an FR-01 clearing answer blocked) | 303 | 299 (8 new) | 306 (8 new) | 258 (10 new) |
| honest: retention demonstrated | 141 | 129 | 132 | 128 |
| honest: readiness first attempts accepted (`use=first_attempt`) | 1,392 | 1,256 | 1,392 | 1,123 |
| honest: readiness sure-correct first attempts | 815 | 746 | 815 | 674 |
| memorizer: accepted / in-gap accepted | 63 / 14 | 51 / 2 | 51 / 2 | 49 / 0 |
| familiar: accepted / in-gap / demonstrated pairs | 100 / 28 / 10 | 75 / 3 / 4 | 75 / 3 / 4 | 72 / 0 / 4 |
| chain_memorizer: accepted / in-gap / demonstrated pairs | 100 / 26 / 12 | 77 / 3 / 8 | 77 / 3 / 8 | 74 / 0 / 8 |
| guesser | 0 | 0 | 0 | 0 |

The no-knowledge learners' demonstrated pairs that survive B/C/E (familiar 4, chain_memorizer 8) rest on delayed
(>= 7 d) re-answers: the C9 allowance (evidence-spec section 13), not the family exemption.

## Rule C (the spec's recommended interim rule)

- **C blocks 96 honest answers** (improver 94, forgetter 2; transfer 0, definitions 0). The owner's condition for using
  C as the interim rule (0 honest answers blocked) is NOT met, so **rule A stays installed** (round 11 did not change
  the exemption predicate).
- Why: the engine cannot tell a learner who learned from a reveal from one who memorised it. Example, improver,
  objective 2.1, family of Q0022 / Q1074 / Q0032: unsure-wrong answers to Q1074 and Q0032 on 2027-01-04 and -06, then
  sure-correct re-answers inside the gap (all `revealed_repeat`), then Q0022 sure-correct on 2027-01-20, accepted under
  A (the siblings' own sure-correct answers exempt their showings) and blocked under C (those sibling answers are not
  key-honest, because the chain started from misses). The improver's answers are genuinely right; C treats the chain
  exactly like the T1 memoriser.
- Benefit: C removes 23-25 of each family memoriser's 100 accepted answers (in-gap acceptances 26-28 -> 3) and its
  in-gap-only promotions (familiar 10 -> 4, chain_memorizer 12 -> 8 demonstrated pairs); for transfer it costs nothing.
- The investigator's earlier figure (objective 2.1 transfer, hand-built histories: key-honest blocks 0 of 203) is
  reproduced on page-written histories: 2.1 transfer accepted A 202, C 202. The honest cost appears only for learners
  who make mistakes first, which the earlier measurement did not include.

## Rule B (strict)

Blocks 354 honest answers (transfer 189: every sibling answered within 7 days of an item re-served by spaced review,
T3); 84 honest demonstrated pairs lost; benefit for the memorisers identical to C.

## Rule E (no own-answer exemption; the literal reading of FA-03 and gate tests 3/4)

- Blocks 528 honest answers (all 528 honest in-gap acceptances): transfer 257, improver 104, forgetter 163,
  definitions 4. Memorisers: in-gap acceptances 0.
- Of the 528 blocked honest answers, **205 only duplicated a unit already credited** in the same concept and dimension
  under E, and **323 were the unit's first credit there**. So E does change distinct-unit counts: 132 honest demonstrated
  pairs are lost (483 -> 351), 10 pairs become at_risk because the answer that would have cleared a miss (FR-01) is
  blocked, retention demonstrated falls 141 -> 128, and readiness loses 269 accepted first attempts (1,392 -> 1,123;
  sure-correct first attempts 815 -> 674).
- E is not "only cosmetic": with families of 2-3 members and spaced review re-serving items within the week, it delays
  honest credit by up to 7 days per family.

## Recommendation for the owner (not a decision)

No rule among those measured both protects every honest learner and closes the chain: A (installed) keeps all honest
credit and leaves 14-28 in-gap acceptances per memoriser over the six objectives; C closes most of them at a cost of 96
honest answers (learners who first make mistakes); B and E cost more. A possible variant not implemented here would let
an honest learner's own earlier MISS on the unit not taint later chains once it is followed by fresh evidence; it would
need its own measurement and the owner's approval.

Raw data: the per-run JSON (`round11_b27_measure.py --out`) is in the session scratchpad (synthetic, not committed);
re-create it with `PYTHONPATH=src python3 tools/mastery_validity_sim.py --keep-histories <dir>` then
`PYTHONPATH=src python3 tools/round11_b27_measure.py <dir>/* --out <file.json> --md <file.md>`.

## Per run

| learner | objective | sure-correct | A accepted | A in-gap | B accepted (blocked) | B in-gap | C accepted (blocked) | C in-gap | E accepted (blocked) | E in-gap | demonstrated A/B/C/E | at_risk A/B/C/E | retention A/B/C/E | readiness sure-correct first attempts A/B/C/E |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chain_memorizer | 1.1 | 196 | 40 | 7 | 33 (7) | 0 | 33 (7) | 0 | 33 (7) | 0 | 2/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| chain_memorizer | 2.1 | 363 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| chain_memorizer | 3.3 | 438 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| chain_memorizer | 4.2 | 193 | 40 | 10 | 33 (7) | 3 | 33 (7) | 3 | 30 (10) | 0 | 10/8/8/8 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| chain_memorizer | 4.9 | 230 | 20 | 9 | 11 (9) | 0 | 11 (9) | 0 | 11 (9) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| chain_memorizer | 5.5 | 348 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| definitions | 1.1 | 15 | 6 | 0 | 6 (0) | 0 | 6 (0) | 0 | 6 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 4/4/4/4 |
| definitions | 2.1 | 147 | 15 | 1 | 15 (0) | 1 | 15 (0) | 1 | 14 (1) | 0 | 4/4/4/4 | 0/0/0/0 | 0/0/0/0 | 15/15/15/14 |
| definitions | 3.3 | 219 | 30 | 1 | 29 (1) | 0 | 30 (0) | 1 | 29 (1) | 0 | 8/8/8/8 | 0/0/0/0 | 0/0/0/0 | 27/26/27/26 |
| definitions | 4.2 | 4 | 2 | 0 | 2 (0) | 0 | 2 (0) | 0 | 2 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 1/1/1/1 | 1/1/1/1 |
| definitions | 4.9 | 6 | 2 | 0 | 2 (0) | 0 | 2 (0) | 0 | 2 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 2/2/2/2 |
| definitions | 5.5 | 223 | 21 | 2 | 20 (1) | 1 | 21 (0) | 2 | 19 (2) | 0 | 7/7/7/7 | 0/0/0/0 | 0/0/0/0 | 20/19/20/18 |
| familiar | 1.1 | 196 | 40 | 7 | 33 (7) | 0 | 33 (7) | 0 | 33 (7) | 0 | 2/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| familiar | 2.1 | 363 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| familiar | 3.3 | 438 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| familiar | 4.2 | 193 | 40 | 12 | 31 (9) | 3 | 31 (9) | 3 | 28 (12) | 0 | 8/4/4/4 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| familiar | 4.9 | 230 | 20 | 9 | 11 (9) | 0 | 11 (9) | 0 | 11 (9) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| familiar | 5.5 | 348 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| forgetter | 1.1 | 581 | 92 | 8 | 92 (0) | 8 | 92 (0) | 8 | 84 (8) | 0 | 0/0/0/0 | 31/31/31/29 | 0/0/0/0 | 0/0/0/0 |
| forgetter | 2.1 | 610 | 186 | 39 | 165 (21) | 18 | 186 (0) | 39 | 147 (39) | 0 | 6/6/6/6 | 51/50/51/48 | 4/4/4/4 | 0/0/0/0 |
| forgetter | 3.3 | 604 | 251 | 54 | 226 (25) | 29 | 249 (2) | 52 | 197 (54) | 0 | 3/1/1/1 | 76/75/78/62 | 1/1/1/1 | 0/0/0/0 |
| forgetter | 4.2 | 579 | 85 | 12 | 85 (0) | 12 | 85 (0) | 12 | 73 (12) | 0 | 0/0/0/0 | 31/31/31/25 | 0/0/0/0 | 0/0/0/0 |
| forgetter | 4.9 | 584 | 118 | 9 | 117 (1) | 8 | 118 (0) | 9 | 109 (9) | 0 | 2/2/2/2 | 40/40/40/35 | 1/1/1/1 | 0/0/0/0 |
| forgetter | 5.5 | 606 | 185 | 41 | 163 (22) | 19 | 185 (0) | 41 | 144 (41) | 0 | 11/10/11/6 | 44/41/44/32 | 6/6/6/5 | 0/0/0/0 |
| guesser | 1.1 | 0 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| guesser | 2.1 | 0 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| guesser | 3.3 | 0 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| guesser | 4.2 | 0 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| guesser | 4.9 | 0 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| guesser | 5.5 | 0 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| improver | 1.1 | 364 | 65 | 6 | 59 (6) | 0 | 59 (6) | 0 | 59 (6) | 0 | 20/15/15/15 | 8/8/8/8 | 5/5/5/5 | 18/18/18/18 |
| improver | 2.1 | 562 | 115 | 27 | 90 (25) | 2 | 90 (25) | 2 | 88 (27) | 0 | 35/18/18/18 | 3/3/3/2 | 16/16/16/16 | 33/33/33/31 |
| improver | 3.3 | 591 | 81 | 13 | 70 (11) | 2 | 70 (11) | 2 | 68 (13) | 0 | 7/5/5/5 | 7/7/7/4 | 17/10/10/10 | 53/53/53/51 |
| improver | 4.2 | 339 | 51 | 11 | 40 (11) | 0 | 40 (11) | 0 | 40 (11) | 0 | 19/12/12/12 | 4/2/2/2 | 6/6/6/6 | 13/13/13/13 |
| improver | 4.9 | 390 | 81 | 11 | 71 (10) | 1 | 71 (10) | 1 | 70 (11) | 0 | 33/22/22/22 | 5/5/5/5 | 8/7/7/7 | 20/20/20/19 |
| improver | 5.5 | 532 | 110 | 36 | 79 (31) | 5 | 79 (31) | 5 | 74 (36) | 0 | 33/14/14/12 | 3/6/6/6 | 14/13/13/13 | 32/32/32/28 |
| memorizer | 1.1 | 176 | 20 | 1 | 20 (0) | 1 | 20 (0) | 1 | 19 (1) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| memorizer | 2.1 | 363 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| memorizer | 3.3 | 393 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| memorizer | 4.2 | 193 | 40 | 12 | 29 (11) | 1 | 29 (11) | 1 | 28 (12) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| memorizer | 4.9 | 213 | 3 | 1 | 2 (1) | 0 | 2 (1) | 0 | 2 (1) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| memorizer | 5.5 | 348 | 0 | 0 | 0 (0) | 0 | 0 (0) | 0 | 0 (0) | 0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| transfer | 1.1 | 840 | 66 | 4 | 66 (0) | 4 | 66 (0) | 4 | 62 (4) | 0 | 31/31/31/29 | 0/0/0/0 | 6/6/6/6 | 52/52/52/48 |
| transfer | 2.1 | 840 | 202 | 60 | 150 (52) | 8 | 202 (0) | 60 | 142 (60) | 0 | 57/53/57/49 | 0/0/0/0 | 15/14/15/14 | 121/100/121/92 |
| transfer | 3.3 | 840 | 295 | 103 | 218 (77) | 26 | 295 (0) | 103 | 192 (103) | 0 | 79/70/79/57 | 0/0/0/0 | 21/21/21/21 | 167/144/167/122 |
| transfer | 4.2 | 840 | 62 | 12 | 60 (2) | 10 | 62 (0) | 12 | 50 (12) | 0 | 31/31/31/25 | 0/0/0/0 | 3/2/3/2 | 51/51/51/42 |
| transfer | 4.9 | 840 | 97 | 11 | 91 (6) | 5 | 97 (0) | 11 | 86 (11) | 0 | 42/41/42/37 | 0/0/0/0 | 5/5/5/5 | 70/69/70/64 |
| transfer | 5.5 | 840 | 191 | 67 | 139 (52) | 15 | 191 (0) | 67 | 124 (67) | 0 | 55/49/55/36 | 0/0/0/0 | 12/11/12/11 | 116/94/116/81 |
