# gap-d235-p3-r1 — independent review (Q7100–Q7181)

**AI review, not SME review.** Independent AI agent; did not draft these items. Nothing is human_verified. Machine-readable verdicts: `docs/completion/staged/gap-d235-p3-r1-review.json` (format consumed by `tools/new_items.py install` / `tools/mr_install.py`: `verdict`, `edits` {field, from, to}, per-item reviewer `evidence_level`). Nothing was installed; the staged file and the bank were not modified.

## Gate
`PYTHONPATH=src python3 tools/new_items.py check docs/completion/staged/gap-d235-p3-r1.json` from a temp cwd: **passed: true**, item_problems {}, batch_problems []. Advisory same_concept_key_warnings: Q7141→Q2160/Q2203, Q7152→Q1467/Q1487/Q1522/Q3744 (both judged below); similar_items advisories for 28 items, each reviewed against the full text of the hit.

Approved subset alone (dry run of `check()` on the 69 approved items, no edits): **passed: true**, no item or batch problems; key positions {1: 16, 2: 19, 3: 17, 4: 17} (max 27.5% < 40%); key longest 5/69 (≤ 30%), shortest 12/69 (≤ 35%). The only remaining advisory is Q7141→Q2160/Q2203 (shared label, judged independent).

## Verdicts
| Verdict | Count |
|---|---|
| approve | 69 |
| approve_with_minor_edits | 0 |
| revise | 13 |
| reject | 0 |

Installable after review: **69**.

## Evidence level (reviewer vs drafter target)
| Level | Drafter targets | Reviewer, all 82 | Reviewer, installable 69 |
|---|---|---|---|
| foundational | 16 | 17 | 12 |
| understanding | 44 | 43 | 39 |
| application | 21 | 21 | 17 |
| advanced | 1 | 1 | 1 |

Agreement with target: 81/82. Per-level: foundational 16/16, understanding 43/44, application 21/21, advanced 1/1. Disagreement: Q7112 (target understanding; genuinely foundational — the key is the bare spyware definition and all distractors are other malware types) → `revise`.

## Independence findings (Rule B, conservative Pattern-P ruling)
Every existing same-concept item (assessments, knowledge checks, retired) was read in full from the live bank (`security_plus_engine.main.QUESTIONS`, read-only), including all option explanations, plus every cross-concept `similar_items` hit. The drafter's independence notes were checked, not trusted.

**Drafter-flagged pairs, judged explicitly:**
- **Q7139 vs Q4400 — GROUPED (flag upheld).** Same template and reasoning ("diverse products undermined by a shared common element → single point of failure"); only the shared element changes. Additionally Pattern P with **Q2475**: the stem restates Q2475's two-tier setup and names its keyed answer (one tier replaced with a different vendor).
- **Q7141 vs Q2160 / KC Q2203 — INDEPENDENT.** Same key label (tabletop), but Q2160/Q2203 identify a discussion-only exercise from its description; Q7141's stem gives no description and asks which exercise is run first for a new plan (progressive sequencing). Not answerable from Q2160's clue.
- **Q7152 vs Q1467 / KC Q1522 (and Q1487, Q3744) — GROUPED (flag upheld).** Superficial variation: classify a rule set by one county/city/state → local/regional; same key and decisive clue.
- **Q7171 vs Q1717 — GROUPED (flag upheld).** Same question (individual's signed acceptance of terms → acknowledgement), only the object changes (device terms vs AUP).

**Drafter 'independent' claims not upheld** (all `revise`): Q7102 (reversed copy of KC Q1093, whose distractor explanation 'A demand for cryptocurrency — That is financial gain' is Q7102's key), Q7131 (same reasoning as Q2462 and Q2010's key), Q7134 (Q2936's setup and key — endpoint protection for laptops — point to the key), Q7151 (paraphrase of Q1463, mirrored 'detects threats' distractor), Q7157 (same assessment as Q2631/Q2558; scoping is not the discriminator), Q7164 (Q3349's same-MTBF W/X pair and its downtime reasoning), Q7168 (mirror of Q3156: key and SLA/SOW distractors), Q7180 (Q2944's setup with one fact toggled and mirrored distractors). Under the conservative ruling these stay grouped until redrafted.

**Borderline pairs judged INDEPENDENT with stated reasons:** Q7100/Q1081 (misconception refutation beyond the definition), Q7103/Q2875 (fact taught only in a distractor explanation), Q7114/Q5249 (recall of Q5249 leads to the wrong option), Q7132/Q2012-Q5832 (diagnosis of a specific bypass), Q7136/Q2808 (cross-concept 3.3-C07; no same-concept family effect), Q7143/Q4409, Q7148/Q1454 (inverse direction but requires discriminating standard types), Q7162/Q1605-Q2649 (Q2649's key is a distractor), Q7167/Q3152 (similar MSA frame, different reasoning; no option restates Q3152's key), Q7178/Q2572-Q3038 (shared key, safety vs efficiency reasoning), Q7179/Q1797, Q7181/Q2944.

**Bank-wide paraphrase / reversed-copy check:** the gate's Jaccard and reversed-copy checks pass for all 82; every similar_items hit was read in full. Beyond the pairs above (Q7102 reversed copy of Q1093), no paraphrase or reversed copy of an item on another concept was found that would let a learner answer by recall within the same concept. No Pattern-P restatement (existing setup + its key in a new stem, either direction) remains among the approved items.

## Accuracy
No key judged incorrect. Non-independence quality defects: Q7112 (level), Q7129 (stem echo: 'jump server' → key 'A jump box'). Quality notes (not blocking): weak distractors in Q7106 (easy network-type vocabulary), Q7122, Q7133, Q7174 (implausible). Sources relied on, named from reviewer knowledge and **not re-fetched in this review**: CompTIA SY0-701 objectives v5.0 (5.1 lists playbooks under Procedures; Q7150); NIST SP 800-121 (Bluetooth WPAN; Q7106); OWASP CSRF Prevention Cheat Sheet / same-origin policy (Q7115); MITRE ATT&CK T1557.001 LLMNR/NBT-NS poisoning (Q7121); IETF Idempotency-Key pattern (Q7114); OpenSSH ProxyJump (Q7128); AICPA SOC 3 general-use report (Q7166); FEMA HSEEP / NIST SP 800-84 progressive exercises (Q7141). Everything else: AI judgement only (notably Q7122, Q7158, Q7160, Q7163, Q7167).

## Items to revise
| ID | Reason |
|---|---|
| Q7102 | Reversed copy of KC Q1093 ('Which sign suggests chaos?' key: damage with no profit; distractor 'A demand for cryptocurrency — That is financial gain'). Q7102 asks which discovery points AWAY from chaos and keys the payment demand, with distractors that are Q1093's/Q0021's chaos signs (unrelated victims, celebrating confusion, no theft). Answerable by recalling Q1093's distractor explanation; same frame, mirrored direction (precedent: Q6840 reversed direction grouped). Redraft on a different discriminating fact (e.g. a target pattern or timing clue) not already keyed or explained in Q0021/Q1093. |
| Q7112 | Level below target: the key is the bare spyware definition and the three distractors are other malware types (worm, adware, ransomware), so the 'commercial product' framing is never tested — recall of Q1337/Q1260 suffices. Genuinely foundational, not understanding. Scenario itself (stalkerware) is not used elsewhere. Revise to make a distractor engage the commercial/legal-sale misconception (e.g. 'legitimate because it is sold openly'). |
| Q7129 | Answer cue: the stem says 'jump server' and the key is 'A jump box' — the shared word 'jump' gives the answer away (stem echo), so the item is not evidence of knowledge. Synonym recall also adds little over Q1991/Q2041. Redraft so the key does not echo the stem (or test a different foundational fact). |
| Q7131 | Same assessment as Q2462 (port/address firewall cannot separate an application on TCP 443; NGFW application identity can) and Q2010 key ('adds app awareness'). The upload-within-webmail twist does not change the reasoning: recalling either item gives the key, and distractor D mirrors Q2010's encryption distractor. Redraft around a different NGFW property (e.g. user identity limits, or what app-ID cannot do without decryption) with reasoning not already keyed. |
| Q7134 | Pattern-P-like dependence on Q2936: small professional firm, ransomware on staff laptops as top risk, choose one control. Q2936's key (endpoint protection for the laptops) points straight at Q7134's key ('MDR watching the laptops' EDR') because no distractor involves endpoint tooling; the operability point the item intends is therefore not what decides it. Redraft so a distractor also offers endpoint protection without 24x7 monitoring (e.g. EDR alerts to the office manager), or change the setup away from Q2936's. |
| Q7139 | Drafter flag upheld. (1) Pattern P with Q2475: the stem restates Q2475's setup (two firewall tiers) and names its keyed answer (one tier replaced with a different vendor) while testing another point — FLAGGED/GROUPED under the conservative ruling. (2) Same template and reasoning as Q4400 ('diverse products undermined by a shared common element -> single point of failure'); only the shared element changes (library -> admin credential), and Q7139's explanation repeats Q4400's 'common point of failure' reasoning. Redraft on a diversity point not already keyed (e.g. diversity in a non-firewall context with a distinct trade-off). |
| Q7151 | Paraphrase of Q1463 ('How do playbooks improve incident response?' key: repeatable steps, consistent in a crisis) in scenario form: the key 'follow tested, written steps rather than one person's memory' is Q1463's key, and distractor C ('detects the ransomware') mirrors Q1463's 'They detect new threats'. Answerable by recalling Q1463. Redraft on a playbook point not already keyed (e.g. a decision point or maintenance trigger not covered by Q2581/Q3355/Q5648). |
| Q7152 | Drafter flag upheld: superficial variation of Q1467, Q1487 and KC Q1522 (classify a rule limited to one city/county/state -> local/regional), same key and same reasoning (geographic reach). The county noise ordinance changes only the example. Also near Q3744. Redraft so the deciding fact is not simply 'set by a locality' (e.g. a case where a local rule looks like an industry or national one). |
| Q7157 | Same assessment as Q2631/Q2558 (and 5.2-C06 Q5705): an event between recurring cycles -> run an event-driven assessment now rather than wait, with mirrored distractors (wait for later report/cycle; continuous monitoring first). The intended new point (scope to what changed) is not what decides it, because the full-reassessment distractor is eliminated by its own 'before acting' delay. Redraft so the scoping decision is the discriminator (e.g. two event-driven options of different scope). |
| Q7164 | Dependent on Q3349: Q3349's models W and X have the same MTBF and different MTTR, and its SEL highlights exactly that pair; Q7164's stem is that setup ('same MTBF, far more downtime') and its key is Q3349's reasoning (downtime = failures x MTTR). Answerable by recalling Q3349 -> FLAGGED/GROUPED. Redraft on an MTBF point not already keyed (e.g. how an observed MTBF should be computed from field data). |
| Q7168 | Mirror of Q3156: BPA governs partners' duties for shared customer data, while uptime belongs in an SLA and a first-rollout's tasks in a SOW. Q7168's key (BPA data terms) and distractors A (SLA uptime) and D (SOW for first installation) mirror Q3156's key and distractors B and C; Q2592 also keys BPA data responsibilities. Answerable by recalling Q3156. Redraft with a decision not already keyed (e.g. which party's obligation governs when the BPA is silent, or exit/data-return enforcement). |
| Q7171 | Drafter flag upheld: superficial variation of Q1717 (employee signs a form accepting the AUP -> acknowledgement), same key and reasoning; only the object changes (device-use terms). The attestation contrast is already in Q1718/Q1751/Q3770. Redraft so the item turns on something Q1717/Q3770/Q4903 do not key. |
| Q7180 | Pattern-P-like dependence on Q2944: same setup (employee knowingly emails company data to a personal account to work at home) with the deciding fact toggled (tool is good, coached twice), and distractors B (awareness email) and C (insider investigation + suspension) mirror Q2944's A and C. Ambiguous -> grouped under the conservative ruling. Redraft with a different behaviour/setting so the escalation reasoning stands on its own. |

## Per-item verdicts
| ID | Concept | Target | Reviewer level | Independence | Verdict |
|---|---|---|---|---|---|
| Q7100 | 2.1-C06 | understanding | understanding | INDEPENDENT | approve |
| Q7101 | 2.1-C13 | understanding | understanding | INDEPENDENT | approve |
| Q7102 | 2.1-C18 | foundational | foundational | GROUPED (FLAGGED) | revise |
| Q7103 | 2.2-C02 | understanding | understanding | INDEPENDENT | approve |
| Q7104 | 2.2-C03 | foundational | foundational | INDEPENDENT | approve |
| Q7105 | 2.2-C03 | understanding | understanding | INDEPENDENT | approve |
| Q7106 | 2.2-C13 | foundational | foundational | INDEPENDENT | approve |
| Q7107 | 2.2-C15 | foundational | foundational | INDEPENDENT | approve |
| Q7108 | 2.2-C26 | application | application | INDEPENDENT | approve |
| Q7109 | 2.3-C01 | application | application | INDEPENDENT | approve |
| Q7110 | 2.3-C14 | understanding | understanding | INDEPENDENT | approve |
| Q7111 | 2.3-C16 | understanding | understanding | INDEPENDENT | approve |
| Q7112 | 2.4-C04 | understanding | foundational | INDEPENDENT | revise |
| Q7113 | 2.4-C18 | foundational | foundational | INDEPENDENT | approve |
| Q7114 | 2.4-C23 | advanced | advanced | INDEPENDENT | approve |
| Q7115 | 2.4-C25 | understanding | understanding | INDEPENDENT | approve |
| Q7116 | 2.4-C26 | application | application | INDEPENDENT | approve |
| Q7117 | 2.4-C31 | understanding | understanding | INDEPENDENT | approve |
| Q7118 | 2.4-C32 | understanding | understanding | INDEPENDENT | approve |
| Q7119 | 2.5-C01 | application | application | INDEPENDENT | approve |
| Q7120 | 2.5-C15 | understanding | understanding | INDEPENDENT | approve |
| Q7121 | 2.5-C17 | application | application | INDEPENDENT | approve |
| Q7122 | 2.5-C17 | understanding | understanding | INDEPENDENT | approve |
| Q7123 | 2.5-C18 | understanding | understanding | INDEPENDENT | approve |
| Q7124 | 3.1-C16 | understanding | understanding | INDEPENDENT | approve |
| Q7125 | 3.1-C27 | understanding | understanding | INDEPENDENT | approve |
| Q7126 | 3.1-C30 | understanding | understanding | INDEPENDENT | approve |
| Q7127 | 3.2-C05 | understanding | understanding | INDEPENDENT | approve |
| Q7128 | 3.2-C11 | application | application | INDEPENDENT | approve |
| Q7129 | 3.2-C11 | foundational | foundational | INDEPENDENT | revise |
| Q7130 | 3.2-C12 | understanding | understanding | INDEPENDENT | approve |
| Q7131 | 3.2-C20 | understanding | understanding | GROUPED (FLAGGED) | revise |
| Q7132 | 3.2-C21 | understanding | understanding | INDEPENDENT | approve |
| Q7133 | 3.2-C23 | understanding | understanding | INDEPENDENT | approve |
| Q7134 | 3.2-C29 | application | application | GROUPED (FLAGGED) | revise |
| Q7135 | 3.3-C04 | application | application | INDEPENDENT | approve |
| Q7136 | 3.3-C09 | application | application | INDEPENDENT | approve |
| Q7137 | 3.3-C11 | understanding | understanding | INDEPENDENT | approve |
| Q7138 | 3.4-C03 | application | application | INDEPENDENT | approve |
| Q7139 | 3.4-C03 | understanding | understanding | GROUPED (FLAGGED) | revise |
| Q7140 | 3.4-C10 | understanding | understanding | INDEPENDENT | approve |
| Q7141 | 3.4-C12 | foundational | foundational | INDEPENDENT | approve |
| Q7142 | 3.4-C13 | understanding | understanding | INDEPENDENT | approve |
| Q7143 | 3.4-C17 | understanding | understanding | INDEPENDENT | approve |
| Q7144 | 3.4-C25 | understanding | understanding | INDEPENDENT | approve |
| Q7145 | 5.1-C04 | foundational | foundational | INDEPENDENT | approve |
| Q7146 | 5.1-C06 | foundational | foundational | INDEPENDENT | approve |
| Q7147 | 5.1-C08 | foundational | foundational | INDEPENDENT | approve |
| Q7148 | 5.1-C11 | foundational | foundational | INDEPENDENT | approve |
| Q7149 | 5.1-C13 | understanding | understanding | INDEPENDENT | approve |
| Q7150 | 5.1-C16 | foundational | foundational | INDEPENDENT | approve |
| Q7151 | 5.1-C16 | understanding | understanding | GROUPED (FLAGGED) | revise |
| Q7152 | 5.1-C20 | foundational | foundational | GROUPED (FLAGGED) | revise |
| Q7153 | 5.1-C21 | understanding | understanding | INDEPENDENT | approve |
| Q7154 | 5.2-C01 | understanding | understanding | INDEPENDENT | approve |
| Q7155 | 5.2-C03 | application | application | INDEPENDENT | approve |
| Q7156 | 5.2-C03 | understanding | understanding | INDEPENDENT | approve |
| Q7157 | 5.2-C05 | application | application | GROUPED (FLAGGED) | revise |
| Q7158 | 5.2-C06 | application | application | INDEPENDENT | approve |
| Q7159 | 5.2-C08 | understanding | understanding | INDEPENDENT | approve |
| Q7160 | 5.2-C17 | application | application | INDEPENDENT | approve |
| Q7161 | 5.2-C18 | application | application | INDEPENDENT | approve |
| Q7162 | 5.2-C21 | application | application | INDEPENDENT | approve |
| Q7163 | 5.2-C21 | understanding | understanding | INDEPENDENT | approve |
| Q7164 | 5.2-C33 | understanding | understanding | GROUPED (FLAGGED) | revise |
| Q7165 | 5.2-C34 | foundational | foundational | INDEPENDENT | approve |
| Q7166 | 5.3-C04 | understanding | understanding | INDEPENDENT | approve |
| Q7167 | 5.3-C11 | application | application | INDEPENDENT | approve |
| Q7168 | 5.3-C14 | application | application | GROUPED (FLAGGED) | revise |
| Q7169 | 5.4-C05 | understanding | understanding | INDEPENDENT | approve |
| Q7170 | 5.4-C08 | understanding | understanding | INDEPENDENT | approve |
| Q7171 | 5.4-C09 | foundational | foundational | GROUPED (FLAGGED) | revise |
| Q7172 | 5.4-C11 | application | application | INDEPENDENT | approve |
| Q7173 | 5.4-C18 | understanding | understanding | INDEPENDENT | approve |
| Q7174 | 5.4-C20 | foundational | foundational | INDEPENDENT | approve |
| Q7175 | 5.5-C04 | understanding | understanding | INDEPENDENT | approve |
| Q7176 | 5.5-C09 | understanding | understanding | INDEPENDENT | approve |
| Q7177 | 5.5-C12 | understanding | understanding | INDEPENDENT | approve |
| Q7178 | 5.5-C13 | application | application | INDEPENDENT | approve |
| Q7179 | 5.5-C16 | understanding | understanding | INDEPENDENT | approve |
| Q7180 | 5.6-C04 | application | application | GROUPED (FLAGGED) | revise |
| Q7181 | 5.6-C04 | understanding | understanding | INDEPENDENT | approve |
