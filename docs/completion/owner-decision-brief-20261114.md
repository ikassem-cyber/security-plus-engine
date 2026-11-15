# Owner decision brief: P-1 to P-8, P-10, P-11, P-13 (2026-11-14)

**What this is.** A plain-English explanation of the decisions still waiting for you, so you can decide or
deliberately defer each one. It is analysis only: nothing here decides, changes or overrides a policy. Where a
document gives a recommendation, it is quoted as that document's recommendation, and "my recommendation" is marked as
mine. Interim behaviour (what the engine does until you decide) is stated for each item; for every item it is
today's behaviour, not a new rule.

**State inspected.** git HEAD `22ac353` (local checkpoint commit; working tree has uncommitted FL-14 changes whose core gate FAILED on 2026-11-14, see the consolidated report); tree fingerprint `41d9bcdca709da69` (src, tests, tests_e2e, tools, docs/completion/pbq-fixes, data/user hashes); FINISH-LINE-TRACKER sha256 `723a80712d774dba…`; learner data hashes progress `5bc5c31d…`, history `aa06d385…` (contents never read).

**Sources (all in the repository).** `docs/completion/FINISH-LINE-TRACKER.md` §B (the decision list);
`docs/completion/evidence-refactor/design.md` §3.3 (legacy rules), §3.4 (census design), §4.2 (stages), §6.3 (owner-pending
list); `docs/completion/evidence-refactor/policy-brief.md` §1–§7 (B-27, B-28, C9, C2, Option B, Spaced Review note);
`docs/completion/evidence-refactor/contract.md` §1.6 and §5 (interim policy values, P-13);
`docs/completion/content-fixes/README.md` (P-11); `src/security_plus_engine/evidence.py` (`EXEMPTION_RULE`,
`pbq_provenance`); `src/security_plus_engine/evidence_schema.py` (`Policy` interim values);
`src/security_plus_engine/mastery_v2.py` and `web_app.py` (P-8).

**Two background facts you need for several items.**
- *Evidence vs. practice.* The engine separates "you answered this" (always saved, always used to schedule reviews)
  from "this answer counts as evidence of mastery" (only answers that pass the evidence rules). Most decisions below
  only move answers between those two groups; none deletes or edits your saved history.
- *Fingerprints.* Since 2026-11-08 (MCQs) and 2026-11-09 (PBQ Practice) each saved answer records a fingerprint of
  the exact question version you saw. Older answers have none, so the engine must guess which version they were for.

**Quick view.**

| Id | Topic | Blocks | My recommendation | Can it wait? |
|---|---|---|---|---|
| P-1 | How to treat old answers without a fingerprint | FL-08 legacy side (S6), FL-10 | decide after the P-3 census; design recommends L-b + L-e with L-c dating | yes, until S6 |
| P-2 | Approve the content-version backfill | FL-08, FL-10 | approve together with P-1 | yes, until S6 |
| P-3 | Allow a read-only, counts-only census of your history | FL-10 exit criterion 8; informs P-1, P-10, P-13 | allow it (or waive explicitly) | yes, until before S6 |
| P-4 | Family exemption rule (B-27/B-28) | trusting mastery figures; T1/T2 tests; FL-10 scope | authorise the extra measurements, then decide (brief recommends C) | not past S8 |
| P-5 | Accuracy ratio for "demonstrated" (C2) | nothing structural | option C (show a consistency indicator, no gate) | yes |
| P-6 | Same-question delayed answers (C9) | nothing structural | measure option E first; keep A meanwhile | yes |
| P-7 | Extend the AI tie-break to Domains 2/3/5 (Option B) | nothing structural | brief's split plan D | yes |
| P-8 | `mastery_v2` preview: freeze or delete | FL-07 last step only | freeze now, decide at the end of S5 | yes, until end of S5 |
| P-10 | Old PBQ results without stored responses | the shadow's legacy PBQ role | decide with P-1 after the census | yes, until S6 |
| P-11 | Move Q5124/Q5233 to objective 4.8 | FL-11 | approve via the recording tool | yes |
| P-13 | Unknown-context reveal naming an attempt | ownership consistency in S5–S7 | follow the design (unowned) after the census count | yes, until S7 |

---

## P-1 Legacy rule for answers without a fingerprint (L-a … L-e)

1. **Meaning.** Your oldest answers (before the fingerprint era) do not say which version of a question you answered.
   Some of those questions were later edited. The engine must choose how to treat such an answer: as if it were for
   today's version, as historical practice, or as unknown.
2. **Practical example.** In early November you answered a question about certificate revocation correctly; the
   question's wording was later changed (design §3.3 counts 637 item versions outside the current version graph and
   8 PBQ replacements). Today (L-a) that answer counts as if it were for the current version, so it can give
   mastery credit for a question you never actually saw. Under the stricter rules it would still schedule reviews
   but give no current mastery credit.
3. **Options** (design §3.3): **L-a** current behaviour (placed by the revision ledger, else current); **L-b**
   timeline: rebuild the missing version history from snapshots and git, then place each answer by date; **L-c** era
   cutoff: an old answer on an item that has changed since is treated as superseded; **L-d** every fingerprint-less
   answer becomes practice only; **L-e** like L-b, but answers that cannot be placed reliably are excluded (unknown).
4. **Recommendation.** The design recommends **L-b where the backfill can place the change, L-e where it cannot, with
   L-c as the dating proxy**, as the only combination that satisfies your earlier statements ("never regraded against
   the current key", "preserve the historical outcome", "if it cannot be validated reliably, exclude it"). My
   recommendation: decide after the P-3 census shows how many of your answers each rule affects.
5. **Risks.** L-a: false current credit on edited items (finding MODES13-01). L-b/L-c: some honest early answers lose
   current credit (they still schedule reviews). L-d: all early history loses mastery credit. L-e: answers in gaps
   of the history are excluded from both schedule and mastery.
6. **Dependencies.** Blocks the legacy part of FL-08 (S6) and FL-10 (the formal review). Needs P-2 to implement L-b.
   Does not block S5.
7. **Deferral.** Safe to wait until S6. Interim: L-a (contract §5, `Policy.legacy_rule = "L-a"`).

## P-2 Approval of the content-version backfill

1. **Meaning.** To place old answers by date (L-b), the engine's record of question versions must be completed from
   older snapshots and git history. That writes new rows into the content-revision ledger: a change to content
   records (not to your learner data).
2. **Practical example.** If question Q1234 changed on 2026-11-07, the backfill adds a dated row saying so; your
   answer from 2026-11-06 can then be recognised as an answer to the older version.
3. **Options.** Approve the backfill (with the tool, tests and an independent review); approve it only for PBQs or
   only for MCQs; or decline it (then only L-a, L-c, L-d or L-e are possible).
4. **Recommendation.** My recommendation: approve it together with your P-1 choice if that choice is L-b; it is the
   mechanism L-b needs.
5. **Risks.** A wrong backfilled edge would misplace answers; the design asks for content-only sources, tests and a
   review. Declining keeps the version history incomplete.
6. **Dependencies.** Blocks FL-08 and FL-10; depends on P-1.
7. **Deferral.** Safe to wait until S6.

## P-3 Read-only census of your real history (or an explicit waiver)

1. **Meaning.** Nobody, human or AI, has ever looked at `data/user`. The design proposes a tool that reads it
   strictly read-only and outputs only counts (no answers, times or confidence values; item ids only if you allow
   them), to measure what each pending rule would change for you.
2. **Practical example.** It would answer questions such as: "How many of my saved answers does the current engine
   reject?", "How many of my answers lack a fingerprint, and how many would L-b move?", "Do I have any unknown-context
   ledger rows (P-13)?"
3. **Options.** Allow the census (you run it, or you authorise one agent run); allow it with item ids; or waive it
   explicitly and accept deciding P-1, P-10 and P-13 without your own numbers.
4. **Recommendation.** My recommendation: allow it, counts only. It is the only way to see the effect on your own
   history, it is designed to fail if any file changes, and it sends nothing anywhere.
5. **Risks.** Any reading of personal data carries some privacy risk; the design limits it to aggregate counts,
   hash checks before and after, and no network. Waiving it means decisions rest on synthetic data only.
6. **Dependencies.** FL-10 exit criterion 8; informs P-1, P-2, P-10 and P-13.
7. **Deferral.** Can wait, but it should run (or be waived) before you decide P-1.

## P-4 Family exemption rule (B-27 and B-28): rules A, B, C, E

1. **Meaning.** Questions about the same scenario form a family. When you see one family member's answer, siblings
   answered soon after are not counted as fresh evidence, except that your own sure, correct answer's feedback is
   excused ("own-answer exemption"). The question is how trustworthy that excusing answer must itself be.
2. **Practical example** (policy brief §1–§2): day 0 you guess wrong on question A and see the key (DMARC); day 6 you
   answer sibling B (or A again) "sure" and correct; day 7.5 you answer sibling C "sure" and correct. Under rule A,
   C counts as fresh evidence even though the chain started from a key you were shown after a guess. Under B, C
   or E it does not.
3. **Options.** **A** (installed, interim): the excusing answer must be valid, sure and correct; **B** it must itself
   be counted evidence; **C** key-honest: the chain must start from an answer you got right before being shown the
   key; **D** keep A and document the gap; **E** no exemption.
4. **Recommendation.** The policy brief recommends **rule C, after extra measurements** (brief §1(d), §6): C blocked
   60 of 68 memoriser acceptances at a cost of 96 honest answers, all from learners who first made mistakes on the
   family; B costs 3.7 times as much honest credit; E blocks the honest "sibling two minutes later" case. The brief's
   §6 also shows the measured gap covers the Adaptive page only. My recommendation: authorise the brief's §6
   measurements (Spaced Review and fixed-form chains, a 28-day horizon, an independent recount), keep A until they
   exist, then decide.
5. **Risks.** A: memorised keys can count as understanding, overstating readiness exactly where the exam tests
   application. C: some honest learners who started with mistakes wait about a week longer for credit (unmeasured
   whether delayed or lost). B: much larger honest cost. E: blocks clearly honest timelines.
6. **Dependencies.** S4 already makes the rule one selectable function (default A). It does not block S5 (each S5
   step must keep today's results under rule A), but it blocks trusting mastery/readiness figures, the T1/T2
   expected-failure tests and the scope of FL-10.
7. **Deferral.** Safe to wait through S5; decide before S8 / the formal review, and before any mastery page leaves
   "experimental".

## P-5 Accuracy ratio for "demonstrated" (C2)

1. **Meaning.** "Demonstrated" currently needs two different questions answered correctly and "sure", at least 12
   hours apart, with no later miss. Earlier misses are forgiven, so a 50 % record can reach "demonstrated".
2. **Practical example** (brief §4): two misses on symmetric vs. asymmetric encryption on day 1, then two sure-correct
   answers on day 2: demonstrated. That is fair if you learned from the misses, weak if the two successes were lucky
   confident guesses.
3. **Options.** **A** no ratio (installed); **B** a lifetime ratio such as 70 %; **C** show a consistency indicator
   next to the level, without changing the rule; **D** recent-window consistency (e.g. 3 of the last 4 correct);
   **E** require a third success after a struggle.
4. **Recommendation.** The brief recommends **C now and simulating D before any gate**. I agree: C changes no figure
   and makes mixed evidence visible to you.
5. **Risks.** A: lucky "sure" guesses can promote (the random sure-guesser reached 134 pairs). B: punishes the learner
   who improves. D/E: new thresholds with unmeasured honest cost. C: needs a small UI change.
6. **Dependencies.** None structural; it is a rule inside the mastery consumer.
7. **Deferral.** Safe to wait indefinitely; interim A (`Policy.c2_accuracy_ratio = None`).

## P-6 Same-question delayed answers (C9)

1. **Meaning.** If you answer the same question correctly and sure at least 7 days after you last saw it, it counts as
   spaced evidence. But options are shown in a fixed order, so remembering "the answer was option 3" is enough.
2. **Practical example** (brief §3): you guess wrong on a certificate-revocation question and see the key (option 3,
   OCSP); 8 days later the same question returns and you click 3 "sure". Today that can supply the second spaced
   success for the application level of PKI.
3. **Options.** **A** keep (installed); **B** a different question is required for spacing; **C** allow it only to
   clear "at risk"; **D** lengthen to 14 days; **E** allow it for recall-level knowledge only (ports, acronyms) and
   require a different question for understanding, application and advanced; **F** shuffle option order on re-serve
   (a feature change).
4. **Recommendation.** The brief recommends **E, measured first; A until then**; F is worth considering separately.
   I agree.
5. **Risks.** A: a memorising learner was promoted on 2,344 pairs in simulation. B: some concepts with only two
   questions become hard to reach. E: honest cost unmeasured. F: changes the pages and needs its own tests.
6. **Dependencies.** None structural (a parameter in the mastery consumer).
7. **Deferral.** Safe to wait; interim A (`Policy.c9_same_item_delayed = "A_keep_cx2"`).

## P-7 Option B for Domains 2, 3 and 5 (AI tie-break on question independence)

1. **Meaning.** Two questions only count as two pieces of evidence if they are not "the same question in disguise".
   AI reviewers grouped look-alikes; uncertain pairs were kept grouped (safe, but some concepts are then left with
   fewer than two independent units). In Domains 1 and 4 you approved one extra AI tie-break ("Option B").
2. **Practical example** (brief §5): a "jump server" question and a "bastion host" question in 3.2. If grouped, both
   together count once; if wrongly split, one memorised fact counts twice.
3. **Options.** **A** no extension (write new questions instead); **B** apply the tie-break to the 105 low-confidence
   links; **C** to all ambiguous links; **D** split plan: new questions for the 75 levels no tie-break can help, the
   tie-break for the 43 levels resting only on low-confidence links, keep the 132 ambiguous-only levels grouped;
   **E** human adjudication.
4. **Recommendation.** The brief recommends **D (split plan)**. I agree.
5. **Risks.** Splitting wrongly lets one fact count twice (the integrity direction); keeping grouped only delays
   credit. D needs new question writing (which the 75 levels need anyway).
6. **Dependencies.** None structural; affects how many Domain 2/3/5 concept levels can reach "demonstrated".
7. **Deferral.** Safe to wait; interim A (`Policy.option_b_domains = ()`).

## P-8 `mastery_v2` (inactive preview): freeze or delete

1. **Meaning.** `mastery_v2.py` is an older, inactive alternative mastery rule kept for comparison. Nothing that
   schedules or grades uses it; the experimental Objective Mastery page shows its states next to v1
   (`web_app.py`, around line 1501).
2. **Practical example.** On the Objective Mastery page you may see a second "v2" state for a concept. It does not
   change your reviews or scores, but it is a second, unverified opinion on the same answers.
3. **Options.** Freeze (keep as-is, clearly labelled, excluded from the refactor); delete (remove the module and its
   column on the page); or adopt it (would need its own review and is not proposed by any document).
4. **Recommendation.** My recommendation: freeze now and decide at the last S5 step, where the design schedules it.
   Deleting earlier would change an experimental page for no study benefit.
5. **Risks.** Freezing keeps unverified figures on an experimental page (already labelled); deleting loses the
   comparison view.
6. **Dependencies.** Blocks only FL-07's last step.
7. **Deferral.** Safe to wait until the end of S5.

## P-10 Legacy PBQ results without stored responses

1. **Meaning.** Older PBQ attempts saved only a score, not your actual responses, so they cannot be re-graded or
   checked. Today they keep a "legacy_derived" role: their stored score can still count.
2. **Practical example.** A PBQ you completed before responses were stored shows 7/8. The engine cannot check whether
   7/8 is right for the version you saw. Note: all 42 PBQ revisions in FL-11a already made earlier attempts at those
   PBQs historical practice, so this affects only older attempts at the PBQs that did not change.
3. **Options.** Keep `legacy_derived` (stored score counts); demote such rows to exposure only (they mark the PBQ as
   seen, no score evidence).
4. **Recommendation.** My recommendation: decide together with P-1 after the census; your stated principle "if it
   cannot be validated reliably, exclude it" points toward exposure only, but the census will show how much PBQ
   evidence you would lose.
5. **Risks.** Keeping: unverifiable scores can count toward the PBQ dimension. Demoting: honest early PBQ work no
   longer counts as evidence (it still marks the PBQ as seen).
6. **Dependencies.** The legacy PBQ role in the shadow ingest (S2) and the S5 readiness-PBQ step use the interim
   value; nothing is blocked while it stays interim.
7. **Deferral.** Safe to wait until S6; interim `legacy_derived` (`Policy.legacy_pbq_role`).

## P-11 Objective remap of Q5124 and Q5233

1. **Meaning.** An AI review (ADVC-04/-05, both low) found that two questions fit objective 4.8 better than their
   current objectives (2.1 and 2.4). Moving them changes which objective your answers to them count toward.
2. **Practical example.** If you answered Q5124 correctly, today it counts toward objective 2.1's mastery; after the
   remap it would count toward 4.8.
3. **Options.** Approve the remap (applied through the recording tool with an invalidating or non-invalidating
   revision row as the tool decides, plus tests); decline (keep them where they are); or retire and replace them.
4. **Recommendation.** My recommendation: approve. Your P-14 decision requires official SY0-701 objective alignment,
   and the change is small and recorded.
5. **Risks.** Approving moves two items' worth of attribution; declining leaves two items mis-aligned (low severity).
6. **Dependencies.** FL-11 only.
7. **Deferral.** Safe to wait.

## P-13 Unknown-context reveal that names an attempt (ADVS3-07)

1. **Meaning.** A few old ledger rows record that an answer was shown, but in a context the engine cannot classify
   (`LEGACY_UNKNOWN`). If such a row names an attempt, should it count as that attempt's own showing (excused), or
   as an unowned showing that counts against it? The design says unowned; production and the shadow currently say
   owned.
2. **Practical example.** A legacy row says "reveal of Q0456, attempt X, context unknown". Owned: your answer X keeps
   its credit. Unowned: answer X is treated as if the key had been shown beforehand, so it may not count as fresh.
3. **Options.** Keep today's behaviour (owned); follow the design (unowned, fail closed).
4. **Recommendation.** My recommendation: follow the design (unowned), after the census counts how many such rows you
   have (census measurement 5). Failing closed matches your other integrity decisions.
5. **Risks.** Keeping owned: an unclassifiable row can excuse its own answer. Unowned: possibly some honest answers
   lose freshness (likely very few; unmeasured).
6. **Dependencies.** Consistency of ownership in S5–S7; interim is today's behaviour in both paths (contract §1.6).
7. **Deferral.** Safe to wait until S7.

---

## What can proceed without any of these decisions

S4 repairs, S5 steps (each must keep today's results under the interim values), FL-11 content sampling, FL-12 and the
Study Release. Interim values are listed in `docs/completion/evidence-refactor/contract.md` §5 and enforced by
`evidence_schema.Policy.check_interim` (the shadow refuses any non-interim value until you decide).

---

## Measurements added 2026-11-14 (owner-approved, read-only; no policy changed)

Everything in this section is **MEASURED** unless marked **INTERPRETATION** or **HYPOTHESIS**. All earlier sections
and recommendations above are unchanged. Tree fingerprint at measurement time: `41d9bcdca709da69` (uncommitted FL-14 changes
present; none of them affects evidence or exemption logic). Scripts and raw outputs are kept outside the repository
(scratchpad, `measure/`); they read synthetic data except the census, which read `data/user` read-only.

### M-1. P-3 history census (your real data; counts only)

Safety: `SPE_DATA_DIR` pointed at an empty temporary directory before any engine import; learner files opened
read-only; SHA-256 of every file compared before and after: **identical** (progress `5bc5c31d…`, history
`aa06d385…`); only aggregate counts were produced (no item ids, answers, times or confidence values).

| Measure | Result |
|---|---|
| Files present | `study_history.json` (10 rows), `progress.json` (6 top-level keys); no PBQ, mock or exposure-ledger file |
| Accepted by the current tree | 9 of 10; 1 rejected (`concept_mismatch`); 0 identity collisions |
| Fingerprints | all 10 rows are from before 2026-11-08 and carry **no** fingerprint |
| Version placement today (L-a) | all 9 accepted answers placed as current (no revision row applies) |
| Distinct items answered | 8 |
| Confidence recorded | 3 of 9 accepted answers; 6 have none (older CLI rows) |
| Items whose graded content changed since commit e2a0ca0 (2026-11-07) | **3 of the 8** answered items |
| Mastery levels today from this history | 8 concept-dimension levels at "emerging"; none demonstrated |
| Effect of L-d (all fingerprint-less = practice only) | those 8 "emerging" levels drop to no evidence; all 9 answers still schedule reviews |
| P-10: PBQ rows without responses | 0 (no PBQ history file) |
| P-13: unknown-context ledger reveals naming an attempt | 0 (no ledger file) |

What it means (**INTERPRETATION**): your real history is small, so P-1, P-10 and P-13 change very little for you today:
at most 9 answers and 8 "emerging" levels; nothing "demonstrated" is at stake. Under L-c the answers on the 3 changed
items would become historical practice; under L-a they currently count as answers to today's version (the
false-current risk described in P-1). L-b and L-e cannot be measured until the backfill (P-2) exists.

### M-2. P-4 measurements (synthetic learners; the exemption policy was NOT changed)

Method: 48 page-written Adaptive runs (8 synthetic learner types x 6 objectives, production writers, controlled
clock) at 14 and 28 days, judged under rules A, B, C and E with `tools/round11_b27_measure.py`; plus page-chain
probes and a cross-implementation recount. Histories were generated under rule A, so this measures each rule on the
same histories, not the histories each rule would produce. Synthetic learners are not real learners.

**(a) Reproducibility.** The 14-day results on the current tree reproduce the published figures exactly: honest
accepted 2,409 / 2,055 / 2,313 / 1,881 (A/B/C/E); honest blocked versus A: B 354, C 96, E 528; memoriser-type in-gap
acceptances A 68, B 8, C 8, E 0; honest demonstrated pairs 483 / 399 / 420 / 351.

**(b) 28-day horizon (brief §6 item 3: delay or loss?).**

| Honest learners (transfer, improver, forgetter, definitions) | A | B | C | E |
|---|---|---|---|---|
| accepted sure-correct, 14 d | 2,409 | 2,055 | 2,313 | 1,881 |
| accepted sure-correct, 28 d | 3,153 | 2,650 | 2,945 | 2,408 |
| blocked versus A, 14 d / 28 d | 0 / 0 | 354 / 503 | 96 / 208 | 528 / 745 |
| demonstrated pairs lost versus A, 14 d / 28 d | 0 / 0 | 84 / 84 | 63 / 70 | 132 / 142 |

| Memoriser-type learners (memorizer, familiar, chain_memorizer) | A | B | C | E |
|---|---|---|---|---|
| in-gap acceptances, 14 d / 28 d | 68 / 723 | 8 / 91 | 8 / 101 | 0 / 0 |
| demonstrated pairs, 14 d / 28 d | 22 / 792 | 12 / 528 | 12 / 528 | 12 / 503 |

- Under C, the honest cost does **not** shrink with more time in this measure: lost demonstrated pairs are 63 at 14
  days and 70 at 28 days, and blocked answers rise from 96 to 208 (improver 206, forgetter 2, transfer 0,
  definitions 0). So C's cost here is a loss within 28 days, not only a delay. **Caveat:** selection was driven by
  rule A, so learners were not re-served items the way a C-governed engine would re-serve them.
- Memoriser-type learners exploit the family exemption much more over a longer horizon under A (in-gap acceptances
  68 → 723; demonstrated 22 → 792). B and C remove about 86 % of those in-gap acceptances at 28 days.
- **INTERPRETATION:** at 28 days memoriser-type learners reach 503–528 demonstrated pairs even under B, C and E,
  which points to same-question delayed answers (P-6, C9) as the larger remaining memorisation route at long
  horizons, independent of the family rule.

**(c) Other pages (brief §6 items 1–2).** Production-writer chains with the middle re-answer written by each page's
writer (history row plus reveal-gate row with that page's context; a proxy that does not drive each page's own
session document):

| Timeline | Middle page | A | B | C | E |
|---|---|---|---|---|---|
| T1 (B-27 sibling chain) | Adaptive Session, Spaced Review, Adaptive Quiz, fixed form (objective test, immediate feedback), Sequential | accepted on all 5 | blocked on all 5 | blocked on all 5 | blocked on all 5 |
| T2 (B-28 same-item chain) | same 5 pages | accepted on all 5 | blocked on all 5 | blocked on all 5 | blocked on all 5 |
| T4 (honest sibling 2 minutes later) | same 5 pages | accepted | accepted | accepted | blocked |

So the rule-A gap is **not limited to the Adaptive page**: the same chains pass through Spaced Review, Adaptive
Quiz, fixed-form immediate feedback and Sequential reveals. Population counts per page were not measured (no
population simulator drives those pages).

**(d) The residual 8 under B and C (brief §6 item 4).** Each of the 8 memoriser-type answers still accepted under B and
C is excused by the same-sitting showings (open showing, answer row, immediate reveal) of an earlier sibling answer
that itself qualifies under B or C; in every case that sibling answer was **not** an unseen first attempt (it had a
prior exposure), and in 6 of 8 it was given within two hours. **INTERPRETATION:** the sibling qualifies because it
is a same-item delayed re-answer counted as evidence after the 7-day gap (C9), so the residual is a C9 effect
feeding the family exemption, not a T1/T2 chain. This replaces the earlier HYPOTHESIS in brief §6 item 4.

**(e) Cross-implementation recount (brief §6 item 5).** Accepted sure-correct answers recounted on all 48 runs
(17,218 sure-correct answers) by production (`evidence.attempt_verdict`) and by the S4 shadow
(`evidence_queries`, a separate code path over the typed ledger): A 2,672 = 2,672; B 2,258 = 2,258; C 2,516 =
2,516; E 2,076 = 2,076; **0 mismatches**; the page-chain probes also matched (0 mismatches). Both implementations were
written by AI agents in this project, so this is a cross-implementation check, not an independent-author recount.

### M-3. What the measurements change in the analysis (recommendations above are unchanged)

- P-1 / P-10 / P-13: low stakes for your current history (M-1). The census no longer blocks these decisions.
- P-4: the evidence now shows the rule-A gap on every page that writes immediate reveals, and that C's honest cost
  in this simulation is a loss (63 → 70 demonstrated pairs) rather than a delay. Whether that cost is acceptable is
  your decision; nothing was changed.
- P-6: the 28-day memoriser figures make C9 the larger remaining memorisation route; measuring option E remains the
  open step.
