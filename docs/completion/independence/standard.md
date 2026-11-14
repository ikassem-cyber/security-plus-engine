# Question-independence standard (USER DECISION 2026-11-09 — Rule B with strict safeguards; permanent)

Applies to the mastery rule "≥ 2 distinct independently reviewed items per concept dimension" (policy v7; thresholds unchanged).

## Same evidence family (count once) when the two items
1. reuse the same concrete scenario (same organisation / system / facts / incident), or are substantially identical questions;
2. are paraphrases or superficial variations of the same assessment (same question asked in other words → same key, same reasoning);
3. allow a learner to answer the second PRIMARILY BY REMEMBERING the first item's specific answer, clues or scenario rather than by
   demonstrating understanding.

## NOT grounds for grouping on their own
- same concept or terminology;
- one item's explanation teaches a fact that another item later tests (learning from explanations, then applying it, is intended);
- one tests a definition and the other genuine application in a meaningfully different scenario;
- shared correct answer reached by different reasoning.

## Safeguards (unchanged)
Mastery thresholds, spacing (first sure-correct ≥ 12 h), revealed-repeat, exposure tracking, content-version, review and readiness
rules stay exactly as in v7. Ambiguous pairs are FLAGGED for independent review and stay grouped (no credit) until resolved.
A script-confirmed quotation is NOT by itself proof of duplicate reasoning.

## Process (to stop oscillation)
1. Deterministic checks first: exact duplicate stems; near-identical stems/keys (high stem similarity + same key text) → candidate
   paraphrases for review.
2. A small independently reviewed BENCHMARK of representative pairs (exact text incl. explanations, verdict, reason) covering every
   rule above, positive and negative.
3. Judges must reach ≥ 90% agreement on the benchmark (held-out portion) before a classification pass; their passes are then
   independently sampled for both linked and independent verdicts.
4. Existing Domain 1+4 results are reconciled by a full Rule-B pass by QUALIFIED judges over all D1/D4 same-concept pairs (earlier
   INDEPENDENT verdicts are not trusted: the benchmark trace found 11 of 26 Rule-B linked pairs had been judged INDEPENDENT in passes
   1–2 and never re-examined); prior verdicts are supplied as context only; ambiguous → flagged;
   Domains 2, 3, 5 use the same standard when scheduled.

## Examples (to be replaced by the reviewed benchmark)
- SAME: Q1733 / Q1734 (same retailer scenario, 5.4-C16); Q2474 / Q6502 (closely related warm-site scenario, 3.4-C08).
- SAME: an item whose stem asks "which X has no legitimate use?" and another item asking the same question in other words.
- INDEPENDENT: a definition item for key escrow and an applied item in a different scenario whose explanation mentions key escrow.
- INDEPENDENT: two items on "managerial controls" that classify different, unrelated example controls.

## Pattern P — "canonical setup restated with the key" (AMBIGUOUS under Rule B; awaiting the user's ruling)
Item B's stem restates item A's setup (often a canonical textbook setup rather than a unique concrete scenario) AND names A's keyed
answer, while B itself tests a different point. Rule B clause 3 (answerable by remembering B's specific clue) and the
definition-vs-application exception both arguably apply. Examples from adjudication: Q0960/Q4625 (business-hours-only account),
Q0652/Q3622 (dark-web monitoring finds customer data), Q0599/Q3707 (automation retains analysts), Q0305/Q2368 (last-four masking).
Operational rule until the user rules (per the user's instruction "ambiguous → flag for independent review, no automatic credit"):
label FLAGGED; FLAGGED pairs are GROUPED (count once). For judge qualification FLAGGED counts with the linked class, so calling a
Pattern-P pair INDEPENDENT is a false-independent error.

## USER RULING on Pattern P (2026-11-09) — conservative
- Genuinely ambiguous Pattern-P pairs stay FLAGGED and GROUPED (one evidence family, no extra credit) until independently resolved.
- Definition → application pairs are NOT automatically grouped: such a pair counts as INDEPENDENT only when an independent reviewer
  establishes that the second item requires distinct reasoning rather than recalling the first item's answer or clues.
- Shared terminology, a canonical textbook setup, or an explanation mentioning another concept is not sufficient by itself for
  dependence.
- If evidence remains ambiguous after review, the pair stays grouped.
Operational effect: judges label FLAGGED; a separate independent reviewer resolves each FLAGGED pair to INDEPENDENT (distinct
reasoning established, with a stated reason) or GROUPED (recall/clue dependence or still ambiguous). Thresholds unchanged.

## Qualification-test blinding requirement (USER, 2026-11-09)
Future judge qualification: the answer key must be inaccessible to candidates until their verdicts are final and locked. Prefer real
workspace/process/permission isolation; same-OS-user file permissions are NOT sufficient; otherwise a coordinator-controlled
evaluation that never exposes the key; candidates must not be able to reconstruct it from files, logs, prompts, transcripts or
calibration artifacts. Never claim technical blinding unless the isolation is verified. Deleting a key or keeping its fingerprint is
not retrospective proof of blinding.

## Final-approval gate requirements (USER, 2026-11-09)
1. Isolation options to evaluate at the qualification gate (not only remote agents): remote isolated agents; separate OS users with
   enforced access controls; isolated containers/VMs; an external evaluation service holding hidden answers. Requirement = VERIFIED
   inaccessibility of hidden labels via transcripts, logs, scratchpads, shared directories, mounts, credentials and prior sessions.
   Document method, verification evidence, residual limits; never claim technical blinding without verification.
2. Any requalification uses FRESH, independently adjudicated held-out cases (no previously exposed cases/answers), calibration
   separated, challenging linked / independent / semantic-paraphrase / Pattern-P cases, false-independent blocker kept, real-bank
   and synthetic reported separately; earlier results kept as historical (not fresh blinded) evidence. No new infrastructure unless
   the gate shows it is necessary.
3. Corrections preserved: BM-49 (Q0869/Q2484) FLAGGED → INDEPENDENT (distinct scenario reasoning beyond the shared CYOD definition).
   Corrected qualification: J1 31/34, 0 FI, provisional; J3 31/34, 0 FI, provisional; J4 32/34, 0 FI, meets criteria, unused;
   J2 33/34, 1 FI, blocked. Original labels, corrections and rationales retained; settled decisions reopened only on new evidence.
4. Full-text limits: J1 skipped explanations; J3 used shortened explanations; chunk completeness ≠ semantic correctness. A pair is
   not independent merely because stems differ if full explanations reveal substantial leakage/equivalent reasoning; shared
   definitions alone do not establish dependence when distinct reasoning is shown. The gate assesses whether full-text verification
   addresses these limits.
5. Error types recorded separately: false-independent, false-linked, disagreements, unresolved uncertainty. Additional review only on
   actual findings and documented risk.
6. Before installing groupings an independent assessment covers qualification validity + blinding limits, corrected benchmark,
   Pattern-P adjudication, full-text spot-check findings, residual false-independent risk, and safety for mastery calculations;
   insufficient ⇒ PENDING/BLOCKED with proportionate remediation; never PASS just because thresholds were met or chunks completed.

## Independence ≠ mastery (USER, 2026-11-09)
INDEPENDENT means two items MAY provide separate evidence (evidence eligibility), never evidence achievement: no mastery, extra
credit, readiness increase, retention, or exam readiness follows from a classification. Credit still requires the established v7
rules: actual attempts, correctness against verified keys, confidence, thresholds, difficulty/level, prior exposure/revealed-repeat,
family eligibility, spacing and delayed retention, practice/mock/PBQ rules — no new thresholds. Reclassification GROUPED→INDEPENDENT
creates no attempt, review event or retention history; mastery/readiness cannot rise merely because eligible families increased;
unresolved dependencies stay grouped. Gate tests (at integration/final approval): (1) reclassification without new activity awards
nothing; (2) two independent items answered incorrectly give no mastery evidence; (3) repeated exposure within one family cannot
satisfy independence; (4) previously exposed answers are not fresh independent evidence; (5) readiness reporting separates eligible
coverage from demonstrated mastery and delayed retention. Recalculation over existing attempts is legitimate, but a classification
change is never treated as new learning. If the implementation already satisfies these, document the evidence instead of rebuilding.

## USER DECISION — Option C for the second-pass review (2026-11-09)
Second-pass judges for chunks 2–8 are SCREENERS, not qualified adjudicators (no qualification test; no verified isolation is
available here — see checkpoint). Their LINKED / FLAGGED outputs are screening flags routed to independent adjudication. Every
screener reads complete stems, options, keys and all explanations; a chunk that cannot be read in full is stopped and reassigned,
never shortened. A pair stays INDEPENDENT only where the applicable review supports distinct reasoning; unresolved ambiguity stays
grouped (no extra credit). After the second pass + Pattern-P adjudication: a fresh reviewer-led spot-check of pairs still
INDEPENDENT, with random and targeted high-risk strata reported separately, prioritising false-independent detection. That check is
NOT technically blinded (reviewers get no prior verdicts, but transcripts/workspace are shared — documented limitation). Material
false-independent errors or an insufficient independent assessment ⇒ gate PENDING + proportionate remediation; never PASS on sample
completion or a zero-error sample alone. Independence = eligibility only (see "Independence ≠ mastery").

## Family construction rule (USER CLARIFICATION 2026-11-09; applies at Phase 2 build and Phase 4 integration)
Edges: every pair whose FINAL class is SAME_FAMILY (directly verified dependency) or GROUPED/GROUPED_AMBIGUOUS (unresolved) is a
binding edge. Pairs finally classified INDEPENDENT (with a documented reasoning distinction) are not edges. Families = connected
components over binding edges (conservative closure): an indirect connection A–B–C keeps A and C in one family even if A–C was
judged INDEPENDENT directly — pairwise independence does not override family-level eligibility; the family counts once. This does
NOT assert A and C are semantically equivalent; it only prevents counting them as separate evidence while a dependency chain joins
them. Splitting: a family may split only when an edge is shown to be erroneous (adjudicated INDEPENDENT with evidence) AND the
remaining binding edges no longer connect the parts — never by cutting a confirmed or ambiguous edge. Large/chained families are
listed for review (not split automatically). No new thresholds; credit still per v7 (Independence ≠ mastery).
Integration tests required: (1) A–B dep, B–C dep, A–C indep ⇒ one family, one opportunity; (2) A–B dep, B–C indep, A–C indep ⇒
{A,B} and {C}; C not merged for sharing a concept; (3) A–B ambiguous ⇒ grouped; (4) removing an erroneous edge splits only if no
binding path remains; (5) reclassification without new activity ⇒ no attempts, review events, retention or mastery.
Large-family QC (USER CLARIFICATION 2026-11-09): conservative grouping ≠ proven semantic equivalence. At P2 report family sizes,
longest dependency chain (graph diameter) and the specific bridging links that join otherwise distinct sub-groups; mark which
families are joined by unresolved (ambiguous) links vs confirmed dependencies, and where members directly test different reasoning
but are connected only indirectly. Flag potential over-grouping (size/structure that materially reduces independent opportunities)
for targeted independent review of the bridging links. Never split for size or for an indirect pair looking independent — only by
an independently supported removal of the bridging link with no remaining binding path. P4 assesses FALSE INDEPENDENCE and
OVER-GROUPING as separate risks and reports the impact on eligible independent evidence opportunities per concept dimension
(eligibility only — no learner attempts, mastery, retention or readiness are created).
