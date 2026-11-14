# G-RB-235 final assessment: Rule-B question families, Domains 2, 3 and 5

- **Assessor:** independent AI. I did none of the screening, adjudication, residual or family-building work.
- **Date:** 2026-11-09.
- **Status:** an AI assessment, not SME verification.
- **Scope of access:** read-only. I opened no `data/user/` files, made no git writes, installed nothing and called no paid
  APIs. This is the only repository file I wrote. My scripts are in the session scratchpad under `final235/`
  (`v.py`, `sel.py`, `b.py`, `lv.py`).
- **Inputs read:** `CLAUDE.md`, `standard.md` (all sections), `g-rb-235-assessment.md`, `g-rb-235-reassessment.md`,
  `residual/r5-selection-method.json`, `residual/r5-1.json`, `residual/r5-2.json`, the R-5 item text
  (`r5d235/pairs1.txt`, `pairs2.txt`), `final-classification-v3.json` / `-v4.json` and `families-proposed-v3.json` /
  `-v4.json`.

## Verdict: PASS, as an eligibility constraint only

The families may be installed as an eligibility constraint, subject to the integration tests, the gap items and two
pre-install conditions:

- **C-1.** Add one edge (§3).
- **C-2.** Restore the per-family documentation that the v4 family file dropped (§5).

Neither condition changes any family-level count that the verdict relies on. The two risks are judged separately:

- **False-independence risk:** no longer material (§4).
- **Over-grouping risk:** material for how attainable mastery is, but it errs toward no credit. It needs an owner
  decision and gap items, not more sampling (§6).

**What I did not base this on:** the fact that the work finished. Both pre-stated R-5 acceptance criteria are met on the
evidence (§2–§3). For one of them (stratum (b)), the evidence is my own full-text reading, because the executed R-5 did
not include that stratum. I state this openly.

## 1. Counts verified by script

| Item | Verified |
|---|---|
| v3 → v4 | 6,428 pairs, same keys. Exactly 2 pairs changed, both INDEPENDENT → GROUPED_AMBIGUOUS with source "R-5 residual flag (grouped conservatively, not adjudicated)": Q1316/Q2867 (R073, 2.4-C32) and Q4400/Q4401 (R088, 3.4-C03). No other class or source changed. |
| v4 totals | 5,782 INDEPENDENT, 259 SAME, 387 AMBIGUOUS. |
| R-5 frame | The v3 INDEPENDENT pairs minus the 160 pairs of residual sample 1 (`p3d235/pairs*.json`): **5,647 pairs**. |
| R-5 draw | `random.Random(20261123).sample(frame, 100)` in file order reproduces all 100 pairs in order. The 100 pairs are distinct, all were v3 INDEPENDENT, and none overlaps sample 1. |
| R-5 verdicts | 100 verdicts across the two files: 98 INDEPENDENT, 2 GROUPED_AMBIGUOUS (R073, R088). Both are reflected in v4. |
| Families v4 | Rebuilt as connected components over every SAME and AMBIGUOUS pair: **350 families / 926 items**, equal to the file. The file's 646 links equal the v4 binding edges, class for class. |
| Levels below 2 | **207**, equal to the file's list. |
| Gate tests | `tests/test_independence_gate.py` run from a temporary working directory with `-t <repo>`: 15 tests, OK. |
| Installation | No families file is installed under `src/security_plus_engine/data/`. |

## 2. R-5 as executed, against R-5 as specified

The reassessment (§7) specified two strata:

- **(a)** 80 pairs, uniform from the 5,784 v3 INDEPENDENT pairs;
- **(b)** 40 pairs from the 704 R-2 pairs that both adjudicators kept, including at least 10 from part 3.

Flags were to go to a separate adjudicator.

What was executed:

- **One uniform draw of 100.** Only 2 of the 100 came from the 704 R-2 pairs (R031 Q1438/Q2675 and R039 Q1982/Q3535),
  and none of those came from part 3.
- **No adjudication of the two flags.** Both were grouped instead. That is the safe direction, so I accept it.

**Stratum (a): met.**

- Criterion: at most 2/80 confirmed dependent, with at most 1 SAME (a rate of 2.5%).
- Result: 2/100 grouped, both AMBIGUOUS and both unadjudicated, so I count them as dependent. 0 SAME.
- Bounds (Wilson 95%): the dependent rate is 2.0% (CI 0.6–7.0%); the SAME rate is 0/100 (upper bound 3.7%).

**Stratum (b): not executed as designed.** This is a specific unmet criterion. Rather than ask for another cycle, I
covered it myself as a fresh full-text reader (§3).

## 3. Full-text reading

### 3a. R-5 pairs: 21 read in full

I read stems, options, keys, explanations, option explanations and selection explanations for these 21 pairs:

- R001–R012;
- R031 and R039 (the two from the R-2 set);
- R037, R060, R062, R071 and R076 (consecutive-ID pairs);
- R073 and R088 (the two flags).

Findings:

- **No missed dependence.** I found 0 SAME and no pair I would move to GROUPED.
- **Borderline but acceptable (3).** In each, an explanation teaches a fact that the other item applies, which the
  standard allows:
  - **R004 Q2412/Q3491.** Q3491 names token replay. Q2412 still requires reading the missing-authentication evidence.
  - **R039 Q1982/Q3535.** Q1982's option explanations mention inline/tap. Q3535 tests failure in the traffic path.
  - **R010 Q2070/Q4345.** Both use "fraud". Q4345 tests integrity specifically.
- **I agree with both groupings:**
  - **R073.** Q2867's explanation restates Q1316's key ("lockout burst = password guessing").
  - **R088.** Both answers rest on one principle: shared code shares flaws.

### 3b. Stratum (b) covered by my own reading: 22 new R-2 kept pairs

Selection: `random.Random(20261124)`. From the 704 pairs, I excluded the 18 already read (16 in the reassessment, plus
R031 and R039), then drew 10 from part 3 and 12 from the other parts.

| Group | Pairs read |
|---|---|
| Part 3 (10) | Q6120/Q6121, Q1442/Q2584, Q2750/Q4307, Q1117/Q2886, Q1217/Q5227, Q4146/Q5204, Q2752/Q3267, Q1383/Q6612, Q2425/Q4230, Q2150/Q2766 |
| Other parts (12) | Q2694/Q3743, Q1648/Q3140, Q2412/Q5246, Q2251/Q2252, Q3158/Q4859, Q1843/Q2958, Q1314/Q2252, Q0006/Q1042, Q3562/Q5421, Q3072/Q5210, Q1291/Q5246, Q1483/Q2712 |

Findings:

- **I would group 1 pair: Q1291/Q5246 (2.4-C19), currently INDEPENDENT (AD235).**
  - Q1291's key ("single-use, time-bound tokens") and its option explanation ("length does not stop replay") answer
    Q5246 almost directly. In Q5246, the only time-bound option is the key, and "longer passwords" is the first
    distractor.
  - This is clause-3 recall, or at least unresolved ambiguity. It matches how R100 (Q1299/Q2423) and X10 (Q3491/Q5246)
    were treated.
  - This becomes **condition C-1:** add Q1291/Q5246 as a GROUPED_AMBIGUOUS edge before installation.
  - I computed the effect: the levels below 2 stay at 207.
- **Borderline but acceptable (5).** In each, the second item needs its own constraint reasoning:
  - Q1648/Q3140 (pen test vs scan, then the exploitability evidence);
  - Q2251/Q2252 (Pattern-P-like naming of CAPTCHA, but B tests online vs offline);
  - Q3562/Q5421 (the latency key partly eliminates one option);
  - Q2150/Q2766 (a canonical cold-site setup, unnamed in B);
  - Q2425/Q4230.
- **The rest (16)** are clearly INDEPENDENT.

### 3c. Stratum (b) against its criterion

| Source | Pairs | Dependent |
|---|---|---|
| Reassessment reading | 16 | 0 |
| R-5 pairs from the R-2 set | 2 | 0 |
| My reading here | 22 | 1 |
| **Total** | **40** (18 from part 3) | **1** |

- The result is 1/40 dependent and 0 SAME (CI 0.4–12.9%), against the pre-stated criterion of "≤ 3/40". **Met.**
- Part 3: 0 of 18 dependent, so the part-3 isolation caveat shows no measured effect.
- **Limitation.** The (b) reviewer is the assessor, not a separate reviewer and adjudicator. I knew these pairs were
  INDEPENDENT, which is unavoidable because every pair in the set is INDEPENDENT by construction. Reading this way is
  not blinded.

## 4. False-independence risk: not material

The evidence now has two adjudication layers and two residual samples.

**The 5,078 pairs that rest on two screeners' silence.**

- They were covered by sample 1's random stratum, by R-3 (the consecutive-ID pattern, 37 of 451 grouped) and by R-5.
- R-5 found 2/100 AMBIGUOUS and 0 SAME. Both flags were pairs that someone could genuinely argue either way, not clear
  SAME pairs.

**The 704 two-adjudicator clearances.**

- In 40 full-text reads, I found 1 ambiguous pair and 0 SAME.

**Projection.**

- Roughly 1–4% of the remaining INDEPENDENT pairs may be arguable Pattern-P or recall pairs.
- Clear SAME pairs are likely under about 2%.

**Impact.** The impact is bounded by policy v7:

- at least 2 distinct reviewed units at the same level;
- at least 12 h spacing;
- fresh evidence;
- verified keys;
- revealed-repeat and exposure rules.

A missed pair can at most let one recalled item count once more. It does not create attempts or credit.

**Judgement.** The remaining risk is ordinary reviewer variance, not a concentrated defect of the kind that triggered the
first PENDING. Another sample would not meet any unmet criterion.

## 5. Family construction: correct, with a documentation regression

- **Correct.** The families are exact connected components over every SAME and GROUPED_AMBIGUOUS edge. None was split
  for size, and none spans two concepts.
- **Regression.** `families-proposed-v4.json` has only `status`, `families`, `links` and `levels_below_2`. It has
  dropped the `family_detail` (per-family bridging links) and `review_flagged` entries that v3 carried for R-6.
  - The links still carry `class` and `decided_by`, so everything can be derived.
  - Even so, the standard's large-family QC asks for these to be reported.
- **Condition C-2 (mechanical, before installation):** regenerate the v4 file, including C-1, with:
  - `family_detail`, giving bridging links marked SAME or AMB and marking which came from low-confidence or
    unadjudicated calls;
  - `review_flagged`, giving size and diameter.

## 6. Over-grouping risk: material for attainability, safe for integrity

I computed levels using `src/security_plus_engine/data/evidence_levels.json`. A level is a concept and evidence level
with at least 2 items but fewer than 2 distinct units.

| Edge set | Concept levels below 2 |
|---|---|
| All v4 binding edges | **207** (227 items absorbed into an existing unit) |
| SAME edges only | 75 |
| Excluding the 105 low-confidence or unadjudicated links | 164 |

The 105 links are: R-1 6, R-2 IND-low 77, R-3 IND-low 20, and R-5 2.

What causes the 207:

- **132 are caused only by AMBIGUOUS links.** They would reach 2 or more if every AMBIGUOUS edge were resolved as
  independent.
- **43 are caused only by low-confidence or unadjudicated links.**

Option B (a bounded tie-break that may remove ambiguous links) was authorised for D1/D4 only. So for D2/3/5:

- none of these links may be removed now;
- the families must not be cut for size.

**Judgement.** Over-grouping is material. It errs toward no credit, so it is not an integrity risk and does not block
PASS.

**Remedies (owner decisions, not PASS conditions):**

1. Decide whether to extend Option B to D2/3/5, starting with the 43 levels that hang on low-confidence links only and
   with the bridges of the large or chained families.
2. Write gap items for the levels that remain below 2.

## 7. Eligibility-only safety

- INDEPENDENT means eligibility only. Installing the families creates no attempts, review events, retention, mastery or
  readiness.
- The required integration tests are the 5 family-construction tests and the 5 independence≠mastery tests. They exist
  and pass.
- When the families are merged with the D1/D4 families, membership must stay disjoint, because `load_families` fails
  closed.

## 8. Limitations

- **Who reviewed.** Every reviewer was an AI.
- **Blinding.** Blinding was by instruction only, in a shared workspace.
- **Stratum (b).** Stratum (b) rests on assessor reading (§3c).
- **The two R-5 flags.** They were not adjudicated. Grouping them is conservative.
- **Pattern P.** Pattern-P outcomes depend on the reviewer.
- **Sample sizes.** Samples are small, so the rates above are uncertainty ranges.
- **Out of scope:** knowledge checks, cross-concept leakage and PBQ subitems.
- **Other gates.** G-RB-235 is separate from G-QB, G-COV, G-ME, G-SC, G-SRT and G-REG.
