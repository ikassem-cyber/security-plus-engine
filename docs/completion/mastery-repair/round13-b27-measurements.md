# B-27 / B-28 re-measured under the corrected system (repair round 13, 2026-11-11)

PENDING OWNER DECISION. Measured by Claude Code (AI agent; not SME or human verification; not independently verified).
**Synthetic learners are scripted behaviour, not real learners.** The owner asked (2026-11-11) for Q4 to be implemented as
an independently testable fix and for the legitimate-credit vs memorisation trade-off to be re-measured under the
corrected system before any broader exemption change. `EXEMPTION_RULE` stays `"status_valid"` (rule A).

## What changed since round 11

Round 13 bounded WHICH SHOWINGS of a qualifying mate answer are exempt (owner Q4, `evidence.own_answer_exempt`): its
own showing, its answer row, and only the immediate-feedback reveal in the same sitting, after the answer, within 12 h,
before any other unit event and before the sitting's next answer. Results pages, later reviews and re-displays never
renew it. It also made every non-conforming record exposure only (Q1/Q5), voided contradictory links (CYC12-02),
fixed identity order dependence (CYC12-03), decoupled support from scheduling (Q3) and made the native PBQ row the
mock source (Q7). The four rules for WHICH ANSWERS qualify are unchanged: A status_valid (installed), B evidence
(strict), C key_honest, E none.

## Method

Same as round 11 (`round11-b27-measurements.md`): `tools/round11_b27_measure.py` judges every history under A, B, C and
E. Two sets of 48 page-written runs (8 learners x objectives 1.1, 2.1, 3.3, 4.2, 4.9, 5.5; production writers under a
controlled clock):
1. **generated under the corrected system**: the final round-13 validity run (`tools/mastery_validity_sim.py
   --keep-histories`), so selection also ran on round-13 verdicts;
2. **the round-12a runs judged by the round-13 code** (isolates the verdict changes from selection changes).

Both sets give IDENTICAL totals, and they equal round 11's totals exactly.

## Results (48 runs; identical for both sets)

| | A (installed) | B strict | C key-honest | E none |
|---|---|---|---|---|
| honest learners: accepted sure-correct (of 11,996) | 2,409 | 2,055 | 2,313 | 1,881 |
| honest answers blocked vs A | - | 354 | **96** (improver 94, forgetter 2; transfer 0, definitions 0) | 528 |
| honest demonstrated pairs (lost vs A) | 483 | 399 (84) | 420 (63) | 351 (132) |
| honest new at_risk pairs vs A (FR-01 clearing answer blocked) | - | 8 | 8 | 10 |
| honest retention demonstrated | 141 | 129 | 132 | 128 |
| honest readiness first attempts / sure-correct first attempts | 1,392 / 815 | 1,256 / 746 | 1,392 / 815 | 1,123 / 674 |
| memorizer: accepted / **in-gap accepted** | 63 / **14** | 51 / 2 | 51 / 2 | 49 / 0 |
| familiar: accepted / **in-gap** / demonstrated pairs | 100 / **28** / 10 | 75 / 3 / 4 | 75 / 3 / 4 | 72 / 0 / 4 |
| chain_memorizer: accepted / **in-gap** / demonstrated pairs | 100 / **26** / 12 | 77 / 3 / 8 | 77 / 3 / 8 | 74 / 0 / 8 |
| guesser | 0 | 0 | 0 | 0 |

E: of its 528 blocked honest answers, 205 only duplicated a unit already credited, 323 were a unit's first credit there.

## T1 / T2 (MODES10-01 / U1) under the corrected system

`tests/test_round11_workflows.FamilyChainRuleOptionsTests` on the real Adaptive page (family FAM-D235-0004):

| Timeline | A | B | C | E |
|---|---|---|---|---|
| T1 guess A d0, sure B d6, sure C d7.5 (MODES10-01) | **C accepted** | blocked | blocked | blocked |
| T2 guess A d0, sure A d6, sure C d7.5 (U1) | **C accepted** | blocked | blocked | blocked |
| T3 honest re-served item then sibling | accepted | blocked | accepted | blocked |
| T4 honest sibling 2 min later | accepted | accepted | accepted | blocked |
| T5 honest recovery after the gap | accepted | accepted | accepted | blocked |
| T6 unsure mate | blocked | blocked | blocked | blocked |

## How much of the memorisation gap did Q4 alone close?

**None of the gap measured on the Adaptive page: 0 of 68 in-gap acceptances (memorizer 14, familiar 28,
chain_memorizer 26: the same as rounds 11 and 12a), and T1/T2 are still accepted under A.** On the Adaptive page every
exempt reveal is the immediate feedback of the mate's own answer in its own session, which Q4 keeps exempt; the chain
works through those reveals, not through late re-displays. Q4 closes the OTHER path, the one MODES11-01 found: a
results page (Custom Quiz / fixed-form review) reopened later, or feedback re-rendered after the sitting, no longer
exempts a sibling answered within seven days (`test_round13.ReopenedResultsPageWorkflowTests`; property P5). The
validity simulation drives only the Adaptive page, so it cannot show that path's size; it is closed by construction and
by test, not measured on learners.

## For the owner

The trade-off is unchanged by the corrected system: A keeps all honest credit and leaves 68 in-gap acceptances (and
the T1/T2 chains) for learners who carry a revealed family key; C closes most of them (68 -> 8) at a cost of 96 honest
answers, all from learners who first made mistakes on the family (improver, forgetter); B and E cost more. No rule
measured both protects every honest learner and closes the chain.

Re-create: `PYTHONPATH=src python3 tools/mastery_validity_sim.py --keep-histories <dir>`, then
`PYTHONPATH=src python3 tools/round11_b27_measure.py <dir>/* --out <file>.json --md <file>.md`.

## Per run (histories generated under the corrected system)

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
