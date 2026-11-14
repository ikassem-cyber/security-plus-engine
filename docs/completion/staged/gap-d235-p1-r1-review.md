# gap-d235-p1-r1 — independent review (Q6900–Q6961)

**AI review, not SME review.** Independent AI agent; did not draft these items. Nothing is human_verified. Machine-readable verdicts: `docs/completion/staged/gap-d235-p1-r1-review.json` (format consumed by `tools/new_items.py install` / `tools/mr_install.py`: `verdict`, `edits` {field, from, to}, per-item reviewer `evidence_level`). The staged file, the drafter's independence notes and the bank were read only; nothing was installed or modified.

## Gate
`PYTHONPATH=src python3 tools/new_items.py check docs/completion/staged/gap-d235-p1-r1.json` from a temp cwd: **passed: true**, item_problems {}, batch_problems []. Advisory: same_concept_key_warnings for 8 foundational items (Q6902, Q6925, Q6937, Q6948, Q6949, Q6950, Q6952, Q6953) and similar_items for 19 items, each judged below. Dry run of `check()` on the 47 installable items (no edits): passed true, no problems.

## Verdicts
| Verdict | Count |
|---|---|
| approve | 47 |
| approve_with_minor_edits | 0 |
| revise | 15 |
| reject | 0 |

Installable after review: **47**.

## Evidence level (reviewer vs drafter target)
| Level | Drafter targets | Reviewer, all 62 | Reviewer, installable 47 |
|---|---|---|---|
| foundational | 19 | 20 | 13 |
| understanding | 34 | 33 | 29 |
| application | 6 | 7 | 4 |
| advanced | 3 | 2 | 1 |

Agreement with target: **60/62**. Per level: foundational 19/19, understanding 33/34, application 6/6, advanced 2/3. Disagreements (both `revise`): Q6923 (target advanced; the stem labels the traffic abusive, so no reading of the resource-consumption indicator is needed and the deciding constraints are incident-response reasoning: application at most for 2.4-C36); Q6954 (target understanding; the stem says the load balancer forwards plain HTTP, so the answer is in the stem: foundational).

## Independence findings (Rule B, conservative Pattern-P ruling)
For every new item, every existing same-concept item (assessments and knowledge checks, including retired Q2285) was read from the live bank (stem, options, key, explanation), plus the cross-concept `similar_items` hits. The drafter's notes were checked, not trusted. Six same-concept claims of independence are not upheld:

| New | Conflicts with | Finding |
|---|---|---|
| Q6904 | Q5149 (Q4130) | stem uses Q5149's keyed control; Q5149's explanation lists what it covers = the three distractors → FLAGGED, `revise` |
| Q6929 | Q1889, Q3521 | reversed copy: Q1889's stem gives 'guests, each running its own full OS, on one host' and this asks for 'guest' → FLAGGED, `revise` |
| Q6937 | Q4315 | Pattern P: Q4315's stem states 'electronic locks release when power fails ... fail-open', which is this item's setup and key → FLAGGED, `revise` |
| Q6951 | Q2079 (Q5409) | Pattern P: restates 'merger plans, named executives only' with Q2079's key 'restricted' → FLAGGED, `revise` |
| Q6952 | Q2081 | superficial variation: employee home addresses/phones vs employee emergency-contact names/phones → GROUPED, `revise` |
| Q6960 | Q2474 (Q6502); Q2479 cross-concept | same distributor / refused hot site / two-week cold site scenario with Q2474's key as setup; Q2479's key (immutable copy, separate credentials) answers it → FLAGGED, `revise` |

Shared-key advisories judged explicitly: Q6902/Q0018-Q1065, Q6925/Q1390-Q1422, Q6948/Q2063, Q6949/Q2067-Q2114 (closest example Q3548, a signed settlement; borderline), Q6950/Q2075-Q2118 and Q6953/Q2083 each classify a different, unrelated example → INDEPENDENT. Q6937 and Q6952 are not upheld (above).

Borderline pairs judged INDEPENDENT, with reasons: Q6901/Q1059-Q1058 (absence of exfiltration is new reasoning), Q6905/Q1137-Q5205 (internal misinformation; the no-discipline point is new, though the 'communicate, don't block' pattern is shared), Q6907/Q1191 (canonical setup reused, key not named; tests write access as a precondition), Q6931/Q1913 (definition → containment scenario), Q6955/Q3558-Q2101 (canonical masking setup; asks about stored data), Q6959/Q2151.

**Cross-concept originality (not same-concept Rule-B edges, but the drafter dismissed them as 'other concepts or shared vocabulary only', which is not accurate):** Q6941 is the same question as Q3675 (4.5-C26), with the same four options and key; Q6926 restates Q0254 (1.4-C13), the forward-secrecy benefit of ECDHE, including a shared distractor; Q6924 has the same scenario and key as Q0847 (4.1-C09), blocking public bucket access by policy; Q6938 restates Q3294 (1.2-C37), a fail-secure server-room door with mechanical egress, whose explanation is this item's key. All four are `revise`: a learner answers them by recalling the other item. Q6943/Q4558 (split-tunnel definition) and Q6939/Q3662 (caching) share a definition but ask different questions; noted, approved.

## Other revise reasons
- Q6922: tests recall of the exam outline ('Security+ lists ...', with objective numbers in the explanation) rather than impossible travel. That is not realistic for the exam.
- Q6927: answer cue. Only the key acts 'on the laptop itself', so no endpoint-protection knowledge is needed, and the distractors are not same-family.
- Q6923: concept fit and level (see above). Distractor 2 is not plausible.
- Q6954: stem cue and level (see above). It also restates the setup of Q2369 (1.4-C10).
- Q6961: the decision is recovery sequencing (3.4-C20). Q2787 keys 'directory services first' for the same dependency reason, and no warm-site property decides the answer.

## Accuracy
No key was judged incorrect. Sources I relied on are named from reviewer knowledge and were **not re-fetched in this review**: RFC 2827 / BCP 38 (Q6914), RFC 9449 DPoP (Q6916), RFC 8446 §4.4.4 and RFC 5246 §7.4.9 Finished (Q6920), IEEE 802.1X roles (Q6941), and Wi-Fi Alliance WPA3-SAE (Q6915). Everything else is AI judgement only. Notes: Q6950's private-vs-confidential distractor follows the curriculum definitions (3.3-C08/C11), but CompTIA does not define that split sharply. Q6935's 'inline but passive' reading of detect-only IPS is defensible but not stated in official text. Q6916 is more detailed than SY0-701 requires. Q6912's polymorphism is not a named SY0-701 bullet. Weak distractors (not blocking): Q6903 B, Q6908 1/3/4, Q6915 3/4, Q6928 2-4, Q6942 3, Q6946 (fake expansions).

## Per-item verdicts
| ID | Concept | Target | Reviewer level | Independence | Verdict |
|---|---|---|---|---|---|
| Q6900 | 2.1-C08 | understanding | understanding | INDEPENDENT | approve |
| Q6901 | 2.1-C11 | understanding | understanding | INDEPENDENT | approve |
| Q6902 | 2.1-C14 | foundational | foundational | INDEPENDENT | approve |
| Q6903 | 2.2-C05 | application | application | INDEPENDENT | approve |
| Q6904 | 2.2-C07 | understanding | understanding | FLAGGED | revise |
| Q6905 | 2.2-C22 | application | application | INDEPENDENT | approve |
| Q6906 | 2.3-C01 | understanding | understanding | INDEPENDENT | approve |
| Q6907 | 2.3-C04 | understanding | understanding | INDEPENDENT | approve |
| Q6908 | 2.3-C15 | understanding | understanding | INDEPENDENT | approve |
| Q6909 | 2.3-C18 | understanding | understanding | INDEPENDENT | approve |
| Q6910 | 2.3-C22 | understanding | understanding | INDEPENDENT | approve |
| Q6911 | 2.3-C23 | understanding | understanding | INDEPENDENT | approve |
| Q6912 | 2.4-C06 | understanding | understanding | INDEPENDENT | approve |
| Q6913 | 2.4-C09 | understanding | understanding | INDEPENDENT | approve |
| Q6914 | 2.4-C14 | understanding | understanding | INDEPENDENT | approve |
| Q6915 | 2.4-C17 | understanding | understanding | INDEPENDENT | approve |
| Q6916 | 2.4-C19 | understanding | understanding | INDEPENDENT | approve |
| Q6917 | 2.4-C21 | understanding | understanding | INDEPENDENT | approve |
| Q6918 | 2.4-C23 | application | application | INDEPENDENT | approve |
| Q6919 | 2.4-C26 | advanced | advanced | INDEPENDENT | approve |
| Q6920 | 2.4-C27 | understanding | understanding | INDEPENDENT | approve |
| Q6921 | 2.4-C30 | understanding | understanding | INDEPENDENT | approve |
| Q6922 | 2.4-C35 | foundational | foundational | INDEPENDENT | revise |
| Q6923 | 2.4-C36 | advanced | application | INDEPENDENT | revise |
| Q6924 | 2.5-C09 | application | application | INDEPENDENT | revise |
| Q6925 | 2.5-C09 | foundational | foundational | INDEPENDENT | approve |
| Q6926 | 2.5-C13 | understanding | understanding | INDEPENDENT | revise |
| Q6927 | 2.5-C14 | foundational | foundational | INDEPENDENT | revise |
| Q6928 | 3.1-C07 | understanding | understanding | INDEPENDENT | approve |
| Q6929 | 3.1-C08 | foundational | foundational | FLAGGED | revise |
| Q6930 | 3.1-C18 | understanding | understanding | INDEPENDENT | approve |
| Q6931 | 3.1-C20 | understanding | understanding | INDEPENDENT | approve |
| Q6932 | 3.1-C29 | understanding | understanding | INDEPENDENT | approve |
| Q6933 | 3.2-C03 | understanding | understanding | INDEPENDENT | approve |
| Q6934 | 3.2-C06 | foundational | foundational | INDEPENDENT | approve |
| Q6935 | 3.2-C06 | understanding | understanding | INDEPENDENT | approve |
| Q6936 | 3.2-C07 | application | application | INDEPENDENT | approve |
| Q6937 | 3.2-C07 | foundational | foundational | FLAGGED | revise |
| Q6938 | 3.2-C08 | understanding | understanding | INDEPENDENT | revise |
| Q6939 | 3.2-C12 | foundational | foundational | INDEPENDENT | approve |
| Q6940 | 3.2-C13 | understanding | understanding | INDEPENDENT | approve |
| Q6941 | 3.2-C16 | foundational | foundational | INDEPENDENT | revise |
| Q6942 | 3.2-C19 | understanding | understanding | INDEPENDENT | approve |
| Q6943 | 3.2-C22 | foundational | foundational | INDEPENDENT | approve |
| Q6944 | 3.2-C25 | foundational | foundational | INDEPENDENT | approve |
| Q6945 | 3.2-C27 | foundational | foundational | INDEPENDENT | approve |
| Q6946 | 3.2-C28 | foundational | foundational | INDEPENDENT | approve |
| Q6947 | 3.2-C30 | foundational | foundational | INDEPENDENT | approve |
| Q6948 | 3.3-C02 | foundational | foundational | INDEPENDENT | approve |
| Q6949 | 3.3-C04 | foundational | foundational | INDEPENDENT | approve |
| Q6950 | 3.3-C08 | foundational | foundational | INDEPENDENT | approve |
| Q6951 | 3.3-C10 | understanding | understanding | FLAGGED | revise |
| Q6952 | 3.3-C11 | foundational | foundational | GROUPED | revise |
| Q6953 | 3.3-C12 | foundational | foundational | INDEPENDENT | approve |
| Q6954 | 3.3-C14 | understanding | foundational | INDEPENDENT | revise |
| Q6955 | 3.3-C21 | understanding | understanding | INDEPENDENT | approve |
| Q6956 | 3.3-C22 | understanding | understanding | INDEPENDENT | approve |
| Q6957 | 3.3-C24 | understanding | understanding | INDEPENDENT | approve |
| Q6958 | 3.4-C06 | understanding | understanding | INDEPENDENT | approve |
| Q6959 | 3.4-C07 | understanding | understanding | INDEPENDENT | approve |
| Q6960 | 3.4-C08 | advanced | advanced | FLAGGED | revise |
| Q6961 | 3.4-C08 | application | application | INDEPENDENT | revise |
