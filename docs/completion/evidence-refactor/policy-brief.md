# Policy brief: B-27, B-28, C2, C9 and Option B

Date: 2026-11-11. Author: a fresh, independent Claude architect (AI agent; not SME, human or Codex verification).
Companion to `design.md` in this folder. **This brief recommends; it decides nothing.** The current authorised
behaviour stays in place until the owner rules.

**Labels.** **CONFIRMED** = a number or behaviour I traced to a file, a measurement document or a probe.
**HYPOTHESIS** = my judgement or an unmeasured claim.

**How strong is the evidence?** Read this before the numbers.
- Every figure below comes from **synthetic learners**: scripted programs that answer questions in a fixed pattern
  (`tools/mastery_validity_sim.py`, `behaviour()`, line 449 onward). For example, the "transfer" learner always
  answers with the key and "sure"; the "memorizer" answers "sure" with the key only if it has seen that exact item
  before. They are not real people. CONFIRMED by reading the code.
- The B-27/B-28 measurements were taken on **Adaptive-page runs only**: 48 runs, 8 learner types × 6 objectives
  (1.1, 2.1, 3.3, 4.2, 4.9, 5.5), 14 days (`round13-b27-measurements.md`). Other pages (Spaced Review, the fixed-form
  quizzes, Sequential) were not measured. CONFIRMED.
- The same implementer team wrote both the rules and the measuring tool. No independent re-implementation has checked
  the counts. HYPOTHESIS that they are right; the T1–T6 timelines (below) were independently reproduced by
  investigation #1 and the MODES reviewers, so the direction of each rule is well supported even if exact counts are
  not.

## Background in one paragraph: why "seeing the answer" matters

Every time the app shows you a question's answer (the feedback after you answer, a results page, a mock review), the
engine assumes you may now remember that answer rather than understand the topic. The written policy (FA-03,
`docs/adaptive-policy.md:46`) says: for 7 days after an item's answer was shown, a correct answer to that same item is
"exposure only", not evidence of mastery. **Scenario families** extend this to groups of questions that share a
scenario: once one family member's answer is shown, its siblings count as "seen" too, because they test the same
scenario and the same answer. Mastery of a concept dimension ("demonstrated") needs two independent, confident, correct
answers at least 12 hours apart.

---

## 1. B-27: may an answer that was itself a repeat "vouch for" a family's showings?

### (a) The question in plain English

When you answer a family member yourself, honestly, you see its answer as feedback. It would be unfair if that
feedback then blocked you from getting credit for a sibling question 2 minutes later: you answered the first one
correctly *before* you saw anything. So round 9 added an **own-answer exemption**: the showings that belong to your own
sure, correct answer do not count as "seen" for the family. B-27 asks: **must that vouching answer itself have been
fresh?** Today it need not be.

**Security+ example.** A scenario family about an email-spoofing incident has three questions:
- A: "Which control lets the receiving server reject mail that fails SPF and DKIM alignment?" (key: DMARC)
- B: the same scenario, asking which DNS record the security team should publish (key: a DMARC TXT record)
- C: the same scenario, asking what policy stops the spoofed mail reaching inboxes (key: `p=reject`)

Timeline T1 (MODES10-01):
1. Day 0: you guess on A and get it wrong. The feedback shows DMARC and the explanation.
2. Day 6: B comes up. You answer "sure" and correct. That answer is a **revealed repeat** (the family's key was shown
   on day 0, under 7 days ago), so B is not evidence. But it is a valid, sure, correct record.
3. Day 7.5: C comes up. You answer "sure" and correct.

Is C fresh evidence? The only family showing in the 7 days before C is B's own showing on day 6. Under the installed
rule (A), B's sure-correct answer vouches for its showing, so C counts as fresh, independent evidence, even though the
whole chain started from a key you were shown after a guess.

### (b) The options (evidence-spec §12; `round13-b27-measurements.md`)

- **A (installed, interim): status-valid.** The vouching answer must be valid, sure and correct. It may itself be a
  revealed repeat.
- **B: strict.** The vouching answer must itself be counted evidence (fresh).
- **C: key-honest.** The vouching answer must be valid, sure and correct, AND every showing of its family in the 7 days
  before it must belong to an earlier key-honest answer. In words: the chain must start from an answer you got right
  before anyone showed you the key.
- **D: accept the chain as a documented limitation** (keep A and say so in the validity report).
- **E: no exemption.** Any family showing within 7 days blocks a sibling, including your own honest answer's feedback.
- **F (not in the spec; my addition): C with a horizon check.** C, plus an explicit statement that a blocked
  within-gap answer only *delays* credit: the same learner can earn it after the 7-day gap. This is not a different
  rule, it is a different way of judging C's cost, and it needs one extra measurement (§1(c)).

### (c) Consequences, with numbers

48 page-written Adaptive runs, 11,996 honest sure-correct answers (CONFIRMED, `round13-b27-measurements.md`; identical
under rounds 11, 13 and 14):

| | A (installed) | B strict | C key-honest | E none |
|---|---|---|---|---|
| Honest answers accepted | 2,409 | 2,055 | 2,313 | 1,881 |
| Honest answers blocked vs A | — | 354 | **96** (improver 94, forgetter 2; transfer 0, definitions 0) | 528 |
| Honest demonstrated pairs (lost vs A) | 483 | 399 (84) | 420 (63) | 351 (132) |
| Honest new at_risk pairs vs A | — | 8 | 8 | 10 |
| Memoriser-type in-gap acceptances (memorizer / familiar / chain_memorizer) | **14 / 28 / 26** (68) | 2 / 3 / 3 (8) | 2 / 3 / 3 (8) | 0 / 0 / 0 |
| Memoriser-type demonstrated pairs (familiar / chain) | 10 / 12 | 4 / 8 | 4 / 8 | 4 / 8 |

The six timelines on the real Adaptive page (`tests/test_round11_workflows.FamilyChainRuleOptionsTests`):

| Timeline | A | B | C | E |
|---|---|---|---|---|
| T1 guess A d0, sure B d6, sure C d7.5 (B-27) | C accepted | blocked | blocked | blocked |
| T2 guess A d0, sure A d6, sure C d7.5 (B-28) | C accepted | blocked | blocked | blocked |
| T3 honest: sure A d0, A re-served d2, sibling B d3 | accepted | **blocked** | accepted | blocked |
| T4 honest sibling 2 min later | accepted | accepted | accepted | **blocked** |
| T5 honest recovery after the gap | accepted | accepted | accepted | blocked |
| T6 unsure mate | blocked | blocked | blocked | blocked |

What the numbers mean:
- **A** keeps every honest answer and lets about 68 memoriser answers through in 48 runs, plus every T1/T2 chain.
- **C** removes 60 of those 68 and costs 96 honest answers. **All 96 belong to learners who first made mistakes on the
  family** (improver, forgetter). For those learners, an answer within 7 days after the key was revealed to them is,
  from the engine's point of view, exactly what a memoriser's answer looks like. The FA-03 policy already says such
  answers are not independent evidence for the same item.
- **B** costs 3.7 times as much honest credit as C for the same memoriser reduction, and blocks the clearly honest T3.
- **E** removes every memoriser acceptance but blocks T4, the case the exemption was created for, and costs 528 honest
  answers (205 of them only duplicated a unit already credited; 323 were a unit's first credit, CONFIRMED).

**Unmeasured, and why it matters:**
1. **Delay or loss?** The runs stop at day 14. A blocked answer at day 3 may be replaced by fresh evidence after day
   10. Nobody has measured how many of C's 63 lost demonstrated pairs come back with a 28-day horizon. If most come
   back, C's real cost is a delay of about a week for learners who started with mistakes.
2. **The residual 8 under B and C.** Why 2/3/3 memoriser acceptances survive B and C has not been explained in any
   document I read. HYPOTHESIS: same-sitting immediate-feedback paths that Q4 keeps exempt. It should be explained
   before B or C is adopted.
3. **Other pages** (see §6 below).
4. **The owner's condition.** The owner earlier required "0 honest answers blocked" for C (checkpoint, round 11). C
   fails that literally. My view (HYPOTHESIS): the 96 are answers the policy itself would not call independent, so the
   condition may be measuring the wrong thing. That is the owner's call.

### (d) Recommendation for genuine Security+ mastery

**Rule C (key-honest), after the extra measurements in §6.** Reasons:
- It closes both demonstrated cheating paths (T1, T2) and keeps every clearly honest timeline (T3, T4, T5).
- Its cost falls only on answers given within 7 days after the learner was shown the family's key following a
  mistake. Those answers cannot be told apart from memorisation, and FA-03 already treats the same-item version of
  them as not independent.
- It costs 0 for the transfer and definitions learners.
- For the Security+ exam, scenario families are where memorising an answer key is most tempting: the scenario recurs
  and only the question angle changes. Letting a key carried from a guess count as two independent proofs of
  understanding overstates readiness exactly where the exam tests application.

If the owner prefers the simplest rule to explain, **B** is defensible but costs much more honest credit for no extra
protection in these measurements.

### (e) Interaction with the refactor

- The refactor makes the exemption one pure function, `exempt(showing, answer, ledger, rule)` (design §2.3, S4). A,
  B, C and E become selectable values; the T1–T6 tests become parametrised tests (design MEM-03..06) that document each
  rule without asserting a policy.
- C needs one chronological pass per family. The ledger's canonical time order gives that for free.
- **Order matters:** decide (or re-confirm "interim A") before stage S4, so the function is written once. The refactor
  does not depend on which rule is chosen.
- An independent reference implementation (design MEM-14) should re-count the table above, so the decision does not
  rest on figures produced by the same tool family that implements the rule.

---

## 2. B-28: same-item key laundering

### (a) The question in plain English

This is the same mechanism with one difference: the repeat in the middle is **the same question**, not a sibling.

**Security+ example.** Using the family above, timeline T2:
1. Day 0: you guess on A ("Which control …?") and get it wrong; the feedback shows DMARC.
2. Day 6: A itself comes back (spaced review). You answer "sure", DMARC. This is a revealed repeat of the same item:
   by FA-03 it is not evidence. But it is a valid, sure, correct record.
3. Day 7.5: sibling C, never shown before. You answer "sure", `p=reject`.

Under rule A, your day-6 repeat of A vouches for A's day-6 showing, so C counts as fresh evidence **and** as an
unseen first attempt for readiness. The key you were shown after a guess has been "laundered" through a repeat of the
same question.

### (b) Options

The same rules as B-27, because the exemption is one rule (spec §12; investigation #1 U1):
A accepts T2; B, C and E block it. D (document it) is also available. No rule was proposed that treats T1 and T2
differently, and I see no reason to: both start from a guess followed by the key.

### (c) Consequences

The B-27 table covers it: T2 is part of the "memoriser-type in-gap acceptances" and appears as its own row in the
timeline table (CONFIRMED). B-28 has no separate count in the 48 runs; HYPOTHESIS that it is a subset of the 68,
because the memorizer learner type (which only knows items it has seen) produces exactly this pattern.

### (d) Recommendation

**Decide B-28 together with B-27, with the same rule (C).** Any rule that only looks at *sibling* answers leaves T2
open (investigation #1 §9). C and B close both.

### (e) Interaction with the refactor

The same exemption function. The refactor adds one test that matters for B-28 specifically: the same-item repeat and
the sibling answer must be judged by the same owner-aware "previous showing" query (design §2.3 rule O). Today two
helpers answer that question differently (CYC14-02), which is why this fix belongs after S4.

---

## 3. C9: does remembering a specific question's answer for 7+ days count as delayed retrieval?

### (a) The question in plain English

Spacing is good learning: recalling something a week later is stronger evidence than recalling it twice in an hour.
Today (policy CX-2), if you answer **the same question** correctly and "sure" at least 7 days after it was last shown,
that counts as fresh spaced evidence. The problem: the engine cannot tell "I remember the concept" from "I remember
that this question's answer is option 3". MCQ options are displayed in the bank's fixed order (the answer radio lists
positions 1..n, `web_app.py:191`; no option shuffling found in `src/`, CONFIRMED by grep), so remembering a position
is enough.

**Security+ example.** Item: "A user reports that a site's certificate is valid but the browser still warns. Which
check is the browser most likely failing?" Key: option 3, "OCSP / revocation status". Day 0 you guess wrong and see
the key. Day 8 the same item returns. You click option 3 "sure". Under CX-2 that is delayed retrieval and can supply
the second spaced success for the "application" dimension of the PKI concept. You may understand revocation now, or
you may remember "the cert one is 3".

For pure recall facts (LDAPS uses port 636; "AAA" stands for authentication, authorisation and accounting) remembering
the answer for a week **is** the skill. For scenario and application items it is not.

### (b) Options (evidence-spec §13; validity report C9)

- **A (installed): keep CX-2.** Same-item delayed answers count for spacing and retention.
- **B: remove same-item delayed marks for spacing.** Two different questions are needed; same-item delayed answers
  still count for retention.
- **C: require a different question for the second spacing mark, but let a same-item delayed answer clear at_risk**
  (already partly the rule FR-01).
- **D: lengthen the threshold** (for example 14 days). A new threshold; needs owner approval.
- **E (my addition): dimension-dependent.** Allow same-item delayed retrieval for the foundational (recall) dimension
  only; require a different question for understanding, application and advanced.
- **F (my addition, a feature change): shuffle option order on re-serve,** recording the display order with the
  answer. A same-item delayed answer then shows recall of the content, not the position. It does not stop someone
  remembering "the answer was OCSP", which for many items is the skill.

### (c) Consequences

CONFIRMED figures (`mastery-validity/report.md`, criterion C9 PARTIAL; `evidence-spec.md` §13):
- the scripted `memorizer_long` learner (remembers keys for 8+ days) is promoted on **2,344** pairs: every reachable
  dimension;
- page-written Adaptive runs: the familiar and chain_memorizer learners reach **22** pairs (10 + 12) through delayed
  same-item re-answers of revealed items;
- a random "sure" guesser gets **134** lucky pairs (L-2; that is C2's concern, listed for completeness);
- the boundary is sharp: Codex cycle 11 showed a memoriser promoted at reveal + 7 days + 2 seconds.

Honest costs of B, C, D, E: **unmeasured**. Investigation #1 noted that B brings back the "rescue guard" problem for
concepts with exactly two questions in a dimension: an honest learner who answered both early and close together has
no way to supply spacing except a delayed same-item answer. How many concept dimensions have exactly two eligible
units is countable from the bank (`mastery.reachability()`), but I did not count it.

What a measurement would need: re-run the validity sim with B, C, D and E as parameters, and report for each the
transfer and improver learners' demonstrated pairs at 14 and 28 days, `memorizer_long` promotions, and the number of
dimensions that become unreachable.

### (d) Recommendation

**E (dimension-dependent), measured first; A until then.** Reasons:
- For Security+, recall dimensions (ports, acronyms, definitions) are legitimately tested by remembering, so a
  delayed same-item correct answer is real evidence there.
- Application and advanced dimensions are what the scenario and PBQ parts of the exam test; there a remembered key is
  weak evidence, and a different question is the honest test.
- E avoids most of B's cost for two-unit concepts, because many of those gaps are in recall dimensions (HYPOTHESIS;
  the count above settles it).
- F is worth considering as a separate, cheap feature for every option, but it changes the page and needs its own
  approval and tests.

### (e) Interaction with the refactor

- The rule lives in one place in the refactored design: the mastery consumer asks the ledger for "the previous
  non-own showing of this item" and compares it with the threshold. Making it dimension-dependent is a parameter, not
  a structural change.
- The C9 labels that already exist (`evidence.evidence_kind`: `new_independent_evidence`,
  `delayed_retrieval_of_known_item`, `spaced_review_practice`) map onto ledger queries unchanged.
- MEM-02 (design §5.4) tests the boundary for whichever rule is chosen.

---

## 4. C2: should "demonstrated" require a minimum accuracy?

### (a) The question in plain English

"Demonstrated" today means: two different questions in the dimension, answered correctly and "sure", at least 12
hours apart, with no miss after them and no missed latest answer. Misses **before** those two successes are cleared
(rule FR-01/AC-01). There is no accuracy ratio. So a learner with a 50 % record can reach "demonstrated".

**Security+ example.** Dimension: application of "symmetric vs asymmetric encryption".
- Day 1: miss (picked RSA for bulk file encryption), miss (picked AES for key exchange).
- Day 2 morning: correct, sure (AES for bulk data).
- Day 2 evening: correct, sure, different question (ECDHE for key exchange).

Result: demonstrated, at 50 % accuracy. That is defensible if you learned from the two misses; it is less convincing
if the two successes were lucky "sure" guesses.

### (b) Options (evidence-spec §14; validity report C2)

- **A (installed): no ratio.**
- **B: lifetime ratio**, e.g. ≥ 70 % of eligible confident answers in the dimension correct, over the last N. A new
  threshold.
- **C: show a consistency indicator** next to the level, without gating.
- **D (my addition): recent-window consistency.** Of the last k eligible confident answers in the dimension (e.g. the
  last 4), at least k−1 correct. Old early-learning misses drop out of the window; a lucky pair amid misses does not.
  A new threshold.
- **E (my addition): extra confirmation after struggle.** If a dimension had m or more misses before the two
  successes, require a third independent success. A new threshold.

### (c) Consequences

CONFIRMED (`mastery-validity/report.md`, C2 PARTIAL):
- transition checks T2a emerging, T2b at_risk, T2c **demonstrated** (miss before two successes), T2d emerging;
- the scripted 50 %-sure "mixed" learner reaches **593** demonstrated pairs (the report's comparison figure is
  "intended 586/2314");
- the random "sure" guesser reaches **134** lucky pairs (L-2).

Unmeasured: the honest cost of B, D or E on the improver learner (who starts with 70 % misses) and their effect on
the sure-guesser. A lifetime ratio (B) would hurt exactly the improver, who is the learner the app is for. D and E
target the lucky-guesser without punishing early learning, but that is a HYPOTHESIS until simulated.

### (d) Recommendation

**C now (no threshold change, makes mixed evidence visible); simulate D before deciding on any gate.**
- For genuine mastery, the risk is not "had misses early" (that is learning) but "two lucky confident guesses". The
  134 lucky pairs of the random sure-guesser are the cleanest measure of that risk, and D is the option aimed at it.
- B penalises the learner who improves, which conflicts with fair credit.
- Confidence is self-reported (L-2). No ratio fixes a learner who always clicks "sure"; calibration reporting (which
  exists) is the right signal there.

### (e) Interaction with the refactor

None structural. C2 is a rule inside the mastery consumer, a pure function over the ledger's accepted answers for one
dimension. The refactor makes it easier to add C (a read-only indicator) because the accepted answers per dimension
are one ledger query. Decide any time; it does not block a stage.

---

## 5. Option B: extending the AI tie-break for question independence to Domains 2, 3 and 5

### (a) The question in plain English

To count as two independent pieces of evidence, two questions must not be "the same question in disguise". AI judges
compared question pairs and grouped look-alikes into families. Where they were unsure ("ambiguous"), the pair was kept
grouped, which is the safe direction: no extra credit. But a concept needs two independent units to reach
"demonstrated", and heavy grouping leaves some concepts with fewer than two. In Domains 1 and 4 the owner authorised
**Option B**: one fresh full-text tie-break, removing a link only when two independent reviewers give specific reasons.
The question is whether to do the same in Domains 2, 3 and 5.

**Security+ example.** Objective 3.2 (secure infrastructure). Question X: "An administrator must reach servers in a
private subnet without exposing them; what should be deployed?" (key: jump server). Question Y: "Which device in a
screened subnet hardens and brokers administrative SSH access?" (key: bastion host). Are these one memorised fact or
two independent tests of the concept? If grouped, a learner gets one unit from both; if wrongly split, a learner who
memorised "jump/bastion" gets two units of credit from one fact.

### (b) Options (evidence-spec §15; limitations §5–§6)

- **A (default): no extension.** Write new questions ("gap items") for the affected concept levels.
- **B: extend Option B to the 105 low-confidence or unadjudicated links**, starting with the 43 levels that depend
  only on them.
- **C: extend Option B to all ambiguous bridges** in large or chained families.
- **D (my addition): a split plan.** Gap items for the 75 levels that are short even with only SAME-family edges
  (no tie-break can help them); Option B for the 43 levels that hang only on low-confidence links; leave the 132
  ambiguous-only levels grouped until gap items or a human review exist.
- **E (my addition): human/SME adjudication** of the disputed links, via the pending C3 human gate.

### (c) Consequences

CONFIRMED (`evidence-spec.md` §15, `limitations.md` §5):
- 207 Domain 2/3/5 concept levels are below 2 units: **132** only because of ambiguous links, **43** only because of
  the 105 low-confidence or unadjudicated links, **75** even with SAME edges alone;
- Option B in D1/D4: 67 disputed links, **53 removed, 14 retained**;
- the D2/3/5 residual screen found **1 SAME pair in an 80-pair random stratum** (a false-independent rate around
  1 %, with a very wide uncertainty from one event in 80);
- over-grouping errs toward less credit, not false mastery; "independence means eligibility, never mastery".

Unmeasured: how many false-independent links B or C would introduce in D2/3/5 (the D1/D4 tie-break has no
ground-truth audit either), and how long gap items take to write and review.

### (d) Recommendation

**D (split plan).** Reasons:
- A false-independent link is the integrity-risk direction: it can let one memorised fact count twice. Over-grouping
  only delays credit. So the conservative default should stay wherever the evidence is ambiguous (the 132).
- The 75 levels need new questions under every option, so writing gap items is unavoidable work anyway.
- The 43 levels resting only on low-confidence links are where a bounded, already-proven procedure (Option B in
  D1/D4) has the best ratio of benefit to risk.
- E is the gold standard but waits on a human reviewer the project does not yet have.

### (e) Interaction with the refactor

None structural. Families are an input to the ledger (the unit map). The refactor should treat the family file like
content: a change to it is recorded (a `FamilyVersion` or a dated edge), so mastery can explain why a concept's
units changed. That is a small extension of the content-version work (design §3), not a dependency. Option B can be
decided and applied before, during or after the refactor.

---

## 6. The MODES13 note: Spaced Review and the rule-A exemption

**What changed.** MODES12-02 found that Spaced Review feedback was wrongly treated as a "results page" (because its
context name ended in `_review`). Round 14 fixed that by having writers declare the reveal kind; Spaced Review
feedback is now `immediate` (CONFIRMED: `evidence.LEDGER_CONTEXTS`, MODES13 ledger census). Immediate feedback of a
sure-correct answer is exactly what rule A exempts. So **a within-gap Spaced Review repeat now vouches for its family
like an Adaptive repeat does** (MODES13 §4, probe `p04 review 0`: a Spaced Review re-answer at day 1 exempts sibling B
10 minutes later).

**Why that matters for B-27.** Spaced Review is the page that **re-serves items you recently saw**. That is the
middle step of T2 (same-item laundering) by design: an item revealed on day 0 comes back days later, you re-answer it
from memory, and under rule A that re-answer then vouches for the family. The 48 measured runs drive only the Adaptive
page (`mastery_validity_sim.adaptive_run`; `page_rows(where="adaptive_quiz")` by default, line 152), so they do not
show how often this happens on Spaced Review.

**Extra measurement needed before the B-27 decision** (HYPOTHESIS that each is feasible with the existing harness):
1. **Spaced Review runs.** Drive the Spaced Review page (or its production writers under the controlled clock) for the
   same 8 learner types and 6 objectives, interleaved with Adaptive sittings as a real learner would use them. Report,
   per rule A/B/C/E: honest accepted answers, memoriser-type in-gap acceptances, and **which page's reveal did the
   vouching** (attribute every in-gap acceptance to the context of the exempting reveal).
2. **Fixed-form immediate feedback and Sequential.** Objective Test, Domain Test, Mixed Practice and Custom Quiz with
   immediate feedback, and Sequential, also write `immediate` reveals that rule A exempts. Measure them the same way.
3. **A 28-day horizon** for all runs, to separate delayed credit from lost credit under C (see §1(c)).
4. **Explain the residual 8** memoriser acceptances under B and C.
5. **An independent recount.** Re-implement rules A/B/C/E from the spec text (a different agent), and recount the 48
   runs plus the new runs, so the decision does not rest on one tool.

Until these exist, the honest statement is: rule A's memorisation gap is measured on one page and is probably larger
across the whole app; how much larger is unknown.

---

## 7. Summary table

| Question | Recommendation | Strength of evidence |
|---|---|---|
| B-27 | Rule C (key-honest), after the §6 measurements; B if simplicity is preferred | Medium: direction confirmed by real-page timelines; counts from one synthetic tool, Adaptive page only |
| B-28 | Same rule as B-27 (C), decided together | Medium: same evidence |
| C9 | Option E (dimension-dependent same-item delayed retrieval), after a parameterised sim; keep A meanwhile | Weak: memoriser figures measured, honest costs unmeasured |
| C2 | Option C (consistency indicator, no gate) now; simulate D (recent window) before any gate | Weak-to-medium: memoriser/guesser figures measured, gate costs unmeasured |
| Option B (D2/3/5) | Split plan D: gap items for 75, Option B for 43, keep 132 grouped | Medium: counts confirmed; false-independent rate based on one event in 80 |
| Spaced Review note | Measure Spaced Review, fixed-form and Sequential chains, a 28-day horizon, and an independent recount before ruling on B-27 | — |

None of these is required to start the refactor's early stages (S0–S3). B-27/B-28 should be settled, or "interim A"
explicitly re-confirmed, before stage S4, so the exemption function is written once.
