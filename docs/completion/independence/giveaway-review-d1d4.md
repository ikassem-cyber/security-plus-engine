# Domain 1 and Domain 4 give-away review and final families

**Reviewer:** W-R, an independent AI agent. W-R drafted none of the judgements it reviewed. This is **AI review, not SME review**, and nothing in it is human-verified.

**Data:** `docs/completion/independence/families-d1d4-final.json`. The question bank was read only, through `engine.QUESTIONS`, using the stem, options, key, explanation, option explanations and selection explanation. Mastery was read only, through `mastery.reachability`. Nothing under `data/user/` was read, and no existing file was changed.

## Standard

**GIVE_AWAY (same family).** After seeing item A, a learner could answer item B by recalling A's specific content. That means one of the following:

- A's text states B's keyed answer, and that statement maps onto B's question.
- A's text states B's discriminating cue together with its answer.
- A and B describe the same concrete scenario.

**TEACHING (independent).** A teaches the concept, and B needs that understanding applied to a different framing. Shared terms or a shared topic are not enough to make a give-away.

**Applying the standard to recall items.** When B is a definition or "why" recall item and A's text states the same proposition B asks for, the pair was judged a give-away. Most of the 99 confirmed pairs are this kind, so the sample was judged the same way to stay consistent.

## 1. The 99 SAME_FAMILY verdicts from g1–g4

Both full items were read for all 99 pairs.

- **Confirmed:** 99.
- **Reversed:** 0. The exact 95% upper bound on the reversal rate is 3.7%.
- **Borderline but kept:** 5.

| Pair | Why it is borderline |
|---|---|
| Q0123/Q3410 | The explanation states "detective" as a control-type label. |
| Q2503/Q4522 | The cue and remedy appear in a distractor rationale. |
| Q0072/Q6402 | The stem's requirement restates the key. |
| Q0383/Q2278 | The same scenario facts appear, plus the fix. |
| Q0934/Q3251 | The stem describes the keyed method, but B is partly solved by elimination. |

The 99 quotes had already been checked as exact substrings. In every case W-R confirmed that the quote gives away the other item's key, not only the concept.

## 2. Sample of INDEPENDENT verdicts

- **Seed:** `20261109`, using `random.Random`, with the populations sorted by pair.
- **Interval:** Clopper-Pearson, two-sided 95%.

| Population | Size | Sampled | Miss | Unclear | Agree | Miss rate (95% CI) | Projected residual misses (upper) |
|---|---|---|---|---|---|---|---|
| g1–g4 INDEPENDENT | 626 | 80 | 12 | 6 | 62 | 15.0% (8.0–24.7%) | ≈94 (155) |
| pass-3b INDEPENDENT pairs not in g1–g4 | 1,844 | 60 | 1 | 1 | 58 | 1.7% (0.04–8.9%) | ≈31 (165) |

If the unclear pairs are counted as misses:

- **g1–g4:** 22.5% (upper bound 33.2%), or about 141 pairs (upper about 208).
- **pass-3b:** 3.3% (upper bound 11.5%), or about 62 pairs (upper about 213).

**g1–g4 misses.** In each of these 12 pairs, one item states the other's keyed proposition. The g1–g4 judges called these concept teaching, but they treated the same pattern as SAME within the 99.

- Q0996/Q2512 (short-lived tokens issued at each run)
- Q0676/Q4507 (definition of exposure factor)
- Q0869/Q4436 (CYOD versus COPE)
- Q0946/Q0947 (OAuth delegated authorization)
- Q0398/Q4659 (monitoring because the attacker may come back)
- Q3298/Q4113 (expiry limits how long a stolen key can be used)
- Q0271/Q3433 (database-level encryption decrypts for queries)
- Q0206/Q3419 (restricted activities)
- Q2360/Q3415 (staging must match production)
- Q0131/Q3409 (a honeytoken has no legitimate use)
- Q0357/Q0358 (automated renewal)
- Q0255/Q0257 (unvetted algorithms)

**pass-3b miss.** Q3130/Q4507 (definition of exposure factor).

**Unclear pairs.** The 7 unclear pairs are listed in the JSON with a note for each.

The 13 misses were added to the families as give-away pairs. The rest of the projected residual was not searched for, so **the families are under-merged**, mainly within g1–g4. Re-judging the g1–g4 INDEPENDENT verdicts against this standard is recommended.

## 3. Final D1/D4 families

- **Method:** union-find over the 99 confirmed pairs plus the 13 added pairs.
- **Result:** 93 families covering 201 items.
  - 83 families are pairs.
  - 10 families have three or more members: FAM-D14-004, -013, -022, -028, -049, -050, -051, -052, -074 and -086.
- **Chaining check:** every family of three or more was checked for chaining.
  - **One split.** {Q0688, Q0689, Q3633} became {Q0688, Q3633}, which share the same unpatchable-controller scenario, plus Q0689 on its own.
    - Q0688/Q0689 rests on a different fact (lateral movement), and Q0689/Q3633 do not give each other away.
    - The cost is one broken confirmed edge, Q0688/Q0689.
  - **The other families with three or more members were kept.** Every link in them rests on one fact, and W-R re-read the members that are not directly paired. Most of them also give each other away. For example:
    - Q0311, Q4106 and Q5104 (salt)
    - Q0673 and Q4505 (CVE versus CVSS)
    - Q4506 and Q3129 (classification routing)
  - The largest family is the rule-based access-control group of 5: Q0956, Q0957, Q3005, Q3006 and Q3688.
- **Not re-judged:** 14 pass-3b chunk-2 SAME pairs that are absent from g1–g4. These are W-Q's accepted changes from SAME to INDEPENDENT, and they are listed in the JSON.

## 4. Intended dimensions with fewer than 2 distinct items

**Method:** `mastery.reachability(engine.QUESTIONS, families={qid: FAM-D14-###})`, run read-only.

- **What counts as one unit:**
  - Reviewed, non-retired assessment MCQs, counted per independence unit (a family counts once).
  - Reviewed PBQ subitem mappings, one per PBQ.
- **Implied foundational dimension:** foundational counts as reached when understanding, application or advanced is reachable, following the policy's `foundational_implied_by`. This applied to 314 of the 325 concepts.
- **Intended dimensions:** foundational, understanding and application for every concept, plus advanced where `advanced_applicable` is true.

**Results:**

- **Concepts:** 325 in Domains 1 and 4.
- **Gaps without families:** 0.
- **Gaps with the 99 confirmed pairs only:** 12.
- **Gaps with the final families:** 13. Each one has exactly 1 unit, and all 13 come from family merges.

| Dimension | Concepts |
|---|---|
| understanding (11) | 1.2-C38, 1.4-C10, 1.4-C24, 4.3-C18, 4.3-C19, 4.3-C21, 4.5-C21, 4.6-C14, 4.7-C03, 4.7-C16, 4.8-C12 |
| application (2) | 1.2-C32, 4.3-C20 |

Because the residual misses were not searched for, this list is a **lower bound**.

## Limits

- **One AI reviewer.** The line between a give-away and concept teaching is a judgement call, and borderline pairs are flagged in the JSON.
- **Small samples.** The confidence intervals are wide, especially for pass-3b.
- **Under-merged families.** About 94 give-aways in g1–g4 and about 31 in pass-3b are projected to remain unmerged.
- **No installation.** No families file was installed.
- **Not SME verification.** Nothing here is human-verified.
