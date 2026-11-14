# G-RB independent final assessment: Rule-B question families, Domains 1 and 4

Assessor: W-Z (independent AI; did none of the classification, adjudication or validation work). Date: 2026-11-09.
This is an AI assessment, not SME verification. Read-only: no learner data, no git writes, no installs, no paid APIs.
I re-derived the counts below with my own scripts, which read the engine through `PYTHONPATH=src` (correct_answer is
1-based) and the evidence JSON files. I also read the item text in full for 45 pairs.

## Verdict: PASS, with two conditions that must be met before install

The evidence standard is met for installing the D1/D4 families **as an eligibility constraint only**. Both conditions
are mechanical and need no further review round:

- **C-1 (before install).** Reclassify X09 (Q0513/Q0514) and X12 (Q0893/Q5437) as GROUPED_AMBIGUOUS, then recompute
  the families. See §5. My recomputation with this change gives 202 families, 49 levels below 2 and 67 opportunities
  removed.
- **C-2 (at integration).** The 5 family-construction tests and the 5 independence≠mastery tests from standard.md must
  pass against the installed file (§9). Install only once they pass.

This PASS does not certify that every pair is classified correctly, and it says nothing about mastery or exam
readiness.

## 1. Completeness of the 4,364-pair review: verified

- **Population.** I derived the population independently from `assessment_pool()`, restricted to domains 1.0 and 4.0.
  This gives 1,810 items in 325 concepts and **4,364 same-concept pairs**, which matches `final-classification-v3.json`
  exactly (0 missing, 0 extra, 0 concept mismatches).
  - Knowledge checks (329 D1/D4 items) and retired items are excluded correctly, because neither can ever be mastery
    evidence.
- **First pass (J1 r1–r4, J3 r5–r8).** All 325 concepts are covered, and fingerprints exist for all 1,810 items. There
  are no duplicates. Linked pairs: 298 (16 SAME, 282 FLAGGED).
- **Second pass (J4 chunk 1, S2–S8 chunks 2–8).** All concepts and items are covered, and `full_text_read=true` on
  S2–S8. Linked pairs: 525 (12 SAME, 513 FLAGGED).
  - Overlap with the first pass: 287 second-only, 60 first-only, 238 linked in both. These match
    `reconciliation-counts.json`.
- **FR-1/FR-2.** Their 282 decisions are exactly the first-pass FLAGGED set (133 INDEPENDENT, all high confidence;
  149 GROUPED).
- **Adjudication queue.** 403 pairs = second-only ∪ the 95 second-pass-vs-FR-independent conflicts ∪ the SAME pairs
  from both passes. AD-1..3 made 403 decisions: 0 duplicates, 0 missing, and none without a reason.
- **Final classification.** Re-applying the stated precedence (AD > FR > both-pass independent) to the raw files
  reproduces `final-classification.json` exactly: 4,047 INDEPENDENT, 292 GROUPED_AMBIGUOUS, 25 SAME.
  - v1→v2 adds exactly the 9 non-independent AD-X outcomes (8 ambiguous, 1 SAME).
  - v2→v3 removes exactly 53 ambiguous edges, all labelled tie-break.
  - The final v3 result is INDEPENDENT 4,091 / GROUPED_AMBIGUOUS 247 / SAME 26. Every pair has exactly one class.
- **Full-text limits.** J1 skipped explanations and J3 shortened them. The full-text second pass over every chunk
  addresses this, because any link found by either pass went to adjudication.

## 2. Qualification validity and blinding limits

- **Qualification results.** After BM-49 was corrected (gold-reexam: FLAGGED → INDEPENDENT, with a reasoned
  rationale), the rescored results are:
  - J1 31/34 with 0 false-independent (FI);
  - J3 31/34 with 0 FI;
  - J4 32/34 with 0 FI;
  - J2 33/34 with 1 FI (blocked).

  `qualification-results-rescored.txt` matches the corrected figures in standard.md.
- **Blinding was by instruction only.** I confirmed this directly: the shared session scratchpad holds world-readable
  coordinator files (`p3/strata.coordinator.json`, `adj17/map.coordinator.json`, `tb/map.coordinator.json`,
  `og/edges.coordinator.json`), and earlier verdicts sit in `docs/completion/independence/`. Any later reviewer could
  have read prior verdicts. The qualification key has been deleted, and its fingerprint is not proof of blinding.
- **How much weight qualification carries.** J1/J3 qualification is therefore PROVISIONAL and is not decisive evidence.
  It is not what supports this PASS. The PASS rests on:
  - the population-wide second pass with full text;
  - adjudication of every flag;
  - the residual and over-grouping reviews;
  - my own re-reading of items.

  Under Option C (user-approved), the screeners were never meant to be qualified adjudicators.

## 3. Pattern-P adjudications and reviewer disagreement

- **FR resolutions.** FR resolved the 282 first-pass flags: 133 INDEPENDENT (all high confidence, each with a reason)
  and 149 GROUPED. The GROUPED set includes 68 low-confidence cases, which stay grouped under the ruling.
- **Disagreement on contested pairs.** The second pass re-flagged 95 pairs that FR had cleared. AD then made 72 of
  them dependent (3 SAME, 69 ambiguous). Pattern-P calls therefore clearly depend on the reviewer. The conservative
  rule resolves this disagreement in the safe direction, by grouping.
- **Same structure, different outcomes.** My reading confirms the root-cause note. In the canonical Pattern-P shape,
  B's stem presupposes A's key while testing a different point. That shape appears both in links that were retained
  and in links that were removed:
  - retained: Q0984/Q3016, Q0119/Q3068, Q0865/Q3189, Q0070/Q3050, Q0599/Q5623;
  - removed: Q0339/Q3427, Q5432/Q6630, Q0587/Q0588, Q0303/Q6405, Q0682/Q6233.

  The outcome follows the reviewers' judgement, not a structural difference. This is accepted residual uncertainty: the
  user ruling allows a definition→application pair to be INDEPENDENT when distinct reasoning is established for the
  application item.

## 4. Second pass and adjudication

- Second-pass flags are treated correctly as screening flags, not as errors.
- **Error accounting against the first pass:**
  - 12 confirmed false-independent (INDEPENDENT → SAME);
  - 70 conservatively grouped (INDEPENDENT → ambiguous);
  - 2 false-linked SAME → INDEPENDENT;
  - 61 FLAGGED → INDEPENDENT.
- The 229 second-pass-only flags cleared by AD each had a first-pass INDEPENDENT verdict as well as the AD decision,
  so two reviewers stand against one screener. That is a reasonable basis.
- **Weakness.** AD decisions carry no confidence field, so low-confidence clearances inside the 230 AD INDEPENDENT
  decisions cannot be identified.

## 5. Residual spot-check: a single-reviewer full-text screening sample with targeted follow-up

- **Stratum A is reproducible.** I reproduced stratum A exactly: `random.Random(20261118).sample` over the v1
  INDEPENDENT keys in file order gives 80/80 matches. The sample has 160 distinct sids and 160 distinct pairs, all
  final-INDEPENDENT when sampled.
- **RC-1/RC-2 results:**

  | Stratum | INDEPENDENT | ambiguous |
  |---|---|---|
  | A-random | 71 | 9 |
  | B adjudicated-independent | 27 | 3 |
  | B similar-fingerprint | 26 | 4 |
  | B family-boundary | 19 | 1 |

- **AD-X follow-up on the 17 flagged pairs:**
  - random stratum: 0 SAME, 4 ambiguous, 5 INDEPENDENT;
  - high-risk stratum: 1 SAME, 4 ambiguous, 3 INDEPENDENT.

  Only these 17 pairs had a second residual reviewer. The other 143 were not confirmed by anyone, and AD-X's findings
  on the 17 say nothing about them.
- **Finding: two pairs kept INDEPENDENT against unresolved doubt (this is condition C-1).** For X09 (Q0513/Q0514) and
  X12 (Q0893/Q5437), AD-X ruled INDEPENDENT with **low** confidence against RC's doubt. Under "if evidence remains
  ambiguous after review, the pair stays grouped" (and Option B, which required two concurring reviewers to remove a
  link), these should be grouped. I read both in full:
  - Q5437 can be answered by recalling Q0893. "Run untrusted code safely → an isolated sandbox, not a VM connected to
    corporate resources", and only one option says "sandbox".
  - Q0513 and Q0514 rest on one fact: signatures miss malware they do not yet know about.
- **My own check of stratum A.** I read in full 12 stratum-A pairs that RC had marked INDEPENDENT and agree with all
  12: R013, R018, R036, R047, R048, R056, R134, R137, R138, R149, R151, R157.

## 6. Risks, assessed separately

### False independence (remaining uncertainty: moderate-low; not material for an eligibility constraint once C-1 is applied)

- **Clear dependence.** No SAME pair was confirmed in the 80 random pairs. Read with caution (one draw, one reviewer,
  instruction-only blinding), the 95% upper bound for clear dependence among final-INDEPENDENT pairs is about 3.7%.
- **Persistent ambiguity.** 4/80 random pairs stayed ambiguous after two reviews (Wilson 95% CI 2–12%). These pairs are
  now grouped. A similar Pattern-P-type disagreement probably remains among the unsampled INDEPENDENT pairs. I state
  this as uncertainty, not as an error rate. These are disagreements that depend on the reviewer, and more passes do
  not resolve them; they are not clear dependencies.
- **Unidirectional reasons in tie-break removals.** For 8 of the 11 removed tie-break links I read, B's stem
  presupposes A's key. The recorded reasons argue only that A does not reveal B; they do not argue that B's stem does
  not reveal A. The ruling permits these removals. The residual effect is that a learner who saw B first could answer
  A from memory.
- **Bounded consequences.** The mastery consequences are limited:
  - only 18 of the 53 removed links (and 56 of the 275 binding edges after C-1) are same-level pairs;
  - credit still needs ≥ 2 distinct reviewed units at the same level, spacing of ≥ 12 h, fresh evidence, and correct
    answers against verified keys.

### Over-grouping (remaining uncertainty: material for attainability, not for integrity)

- **Size of the effect after v3.** 247 ambiguous and 26 SAME binding edges remain. 48 concept levels have fewer than 2
  eligible units, and 66 opportunities are removed (49 and 67 after C-1).
- **Evidence of over-grouping.**
  - In the 14 retained tie-break links, one of the two reviewers called each pair independent.
  - OG-1 documented 67 links with distinct reasoning, of which 14 were kept.
  - I judge at least three retained links to be probably independent: Q0269/Q5052, Q0352/Q5112 and Q0547/Q3612.
- **Why it is acceptable.** Over-grouping errs toward giving no credit. Under the user-approved stopping rule
  (Option B: no further rounds), it is a known cost. The remedy is new items for the 48–49 affected levels; the
  classification is not reopened.

## 7. Tie-break validation quality: adequate but thin

- **Procedure followed.** TB-1 reviewed exactly the 67 disputed links and ruled 54 INDEPENDENT and 13 ambiguous. 53
  links were removed and 14 retained: TB-1's 13 ambiguous calls, plus T59, which was rejected because its reasons were
  inadequate.
- **The one rejection was sound.** I read T59 (Q0547/Q3612); rejecting OG-1's reason there was correct.
- **Removed links I read (11): T07, T08, T10, T14, T27, T32, T34, T44, T48, T52, T62.** Both reasons are pair-specific
  and name each item's decision. I accept all 11 under the ruling, with the directionality caveat from §6.
- **Retained links I read (12): T02, T03, T04, T11, T17, T24, T28, T29, T36, T55, T59, T64.** Keeping them is
  consistent with the rule.
- **Weakness.** The coordinator's validation note is one boilerplate sentence repeated for all 53 removals. It records
  no pair-specific check, and nothing was validated in the B→A direction.

## 8. Family construction: correct

- Connected components rebuilt over the v3 SAME and ambiguous edges are identical to `families-proposed-v3.json`:
  - 200 families covering 459 items;
  - sizes: 148 of 2, 46 of 3, 5 of 4, 1 of 5;
  - no family spans more than one concept.
- No unresolved pair yields independent credit: every GROUPED or SAME pair is an edge.
- I also re-derived levels below 2 and opportunities removed for v1, v2 and v3, using
  `data/evidence_levels.json`: 75/94, 79/98 and 48/66 respectively. All match the reported figures.
- **Large or chained families (v3, my derivation): 6.** The largest is 1.2-C09 {Q0070, Q0071, Q3050, Q4010, Q4011}.
  - Its diameter is 4, and it is joined by 1 SAME and 3 ambiguous links.
  - Q3050 and Q4011 test different reasoning and are connected only indirectly.
  - The families were not split, which is correct.
- **Documentation gap.** `review_flagged` (bridging links, diameter) exists only for the pre-tie-break
  `families-proposed.json`. It should be regenerated for the installed version.

## 9. Integration safety for mastery

- The engine already consumes an item→family partition: `evidence.load_families` / `independence_unit`, with
  fail-closed validation, family-based unit exposure (`unit_seen`), and an existing test
  `test_synthetic_family_counts_once_everywhere`.
- No `data/scenario_families.json` is installed. Installation is eligibility only: it creates no attempts, review
  events or retention history.
- **Tests required at integration (C-2), none of which exist yet as named tests:**
  - Family construction:
    1. A–B dep, B–C dep, A–C indep ⇒ one family;
    2. A–B dep, B–C indep, A–C indep ⇒ {A,B} and {C};
    3. A–B ambiguous ⇒ grouped;
    4. removing an erroneous edge splits only if no binding path remains;
    5. reclassification without new activity ⇒ no attempts, review events, retention or mastery.
  - Independence ≠ mastery:
    1. reclassification awards nothing;
    2. two independent items answered incorrectly give no evidence;
    3. repeated exposure within one family cannot satisfy independence;
    4. previously exposed answers are not fresh;
    5. readiness separates eligible coverage from demonstrated mastery and delayed retention.
- **Merging.** Merge with any D2/3/5 or interim families without double membership; the validator rejects an item in
  two families.

## 10. Limitations

- **PBQs.** PBQ subitems are not counted in the opportunity figures.
- **Out of scope:** Domains 2, 3 and 5 (G-RB-235), knowledge checks, and cross-concept leakage. Only the deterministic
  bank-wide duplicate check covered cross-concept pairs.
- **Blinding.** All review was blinded by instruction only, in a shared workspace.
- **Who reviewed.** Every reviewer was an AI. Nothing here is human-verified.
- **Pattern P.** Pattern-P outcomes depend on the reviewer.
- **What PASS means.** Independence means eligibility only. G-RB is separate from G-QB, G-COV, G-ME, G-SC, G-SRT and
  G-REG.
