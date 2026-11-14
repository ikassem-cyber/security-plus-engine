# gap-d235-p2-r1 — independent review (Q7000–Q7062)

**AI review, not SME review.** Independent AI agent; did not draft these items. Nothing is human_verified. Machine-readable verdicts: `docs/completion/staged/gap-d235-p2-r1-review.json` (format consumed by `tools/new_items.py install` / `tools/mr_install.py`: `verdict`, `edits` {field, from, to}, per-item reviewer `evidence_level`). Nothing was installed; the staged file, the bank and `data/user/` were not touched.

## Gate
`PYTHONPATH=src python3 tools/new_items.py check docs/completion/staged/gap-d235-p2-r1.json` from a temp cwd: **passed: true**, item_problems {}, batch_problems []. Advisory same_concept_key_warnings Q7011→Q1465/Q1485/Q1520, Q7014→Q1469/Q1524, Q7034→Q1665/Q1693, Q7046→Q1764, Q7049→Q1772/Q1804 — all five upheld as Rule-B conflicts (below). similar_items advisories for 21 items reviewed individually. Dry run of this review (edit applied, 44 installable items) through `check()`: passed true, no problems, no same-concept key warnings.

## Verdicts
| Verdict | Count |
|---|---|
| approve | 43 |
| approve_with_minor_edits | 1 |
| revise | 19 |
| reject | 0 |

Installable after review: **44**. Edit: Q7027 prompt — the stem asked how "Security+ groups" register elements (exam-outline recall, unrealistic); rewritten as a functional question with the same key (risk threshold) and distractors.

## Evidence level (reviewer vs drafter target)
| Level | Drafter targets | Reviewer, all 63 | Reviewer, installable 44 |
|---|---|---|---|
| foundational | 26 | 26 | 13 |
| understanding | 36 | 36 | 31 |
| application | 1 | 1 | 0 |
| advanced | 0 | 0 | 0 |

Agreement with target: 63/63 (foundational 26/26, understanding 36/36, application 1/1). No item was revised for level; the only application item (Q7036) is revised for independence.

## Independence findings (Rule B, conservative Pattern-P ruling)
Every existing same-concept item (assessments and knowledge checks; live bank via `security_plus_engine.main.QUESTIONS`, read-only) was read in full — stem, options, key, explanation and every option explanation — for each new item. The drafter's notes were checked, not trusted. 17 items are GROUPED/FLAGGED (no extra credit); 2 more are revised for quality/cue only:

| New | Finding |
|---|---|
| Q7003 | Q2477 key (+Q5424/Q2780 stems) states the keyed fact |
| Q7007 | reversed copy of Q2186/KC Q2202 definition |
| Q7008 | key restates Q1435 key; Q2671 |
| Q7011 | same litigation clue as Q1465/Q1485/KC Q1520 (gate same-key) |
| Q7012 | Q1486 stem gives the contract-vs-government distinction; Q1466 e1 |
| Q7013 | key restates Q4750 key; city clue as Q1467 |
| Q7014 | same many-countries clue as KC Q1524/Q1469 (gate same-key) |
| Q7018 | only option with "controller"; Q1530/Q1476 definition in stem |
| Q7034 | expansion printed in Q1665 key and several stems (gate same-key) |
| Q7036 | reversed direction of Q3150 / Q4853 key (no duty) |
| Q7040 | Q1707 setup + Q1708 key |
| Q7041 | same contrast and setup as KC Q1748; Q3768 |
| Q7043 | same assessment as Q2992 (business leader, not DBA) |
| Q7046 | same signed-declaration clue as Q1764 (gate same-key) |
| Q7049 | same authority-requires clue as Q1772/KC Q1804 (gate same-key) |
| Q7053 | reversed copy of Q1784/KC Q1810 definition |
| Q7060 | same public-disclosure clue as Q1842 |
| Q7048 | quality/cue: only option mentioning an auditor; implausible distractors (independence otherwise acceptable) |
| Q7051 | quality: implausible distractors (bakery, book club, blog) |

Rule applied consistently: a new item is grouped when an existing same-concept item's key (or the decisive clue in its stem) answers it with no further reasoning, when it is a reversed definition, or when it repeats an existing contrast/setup; classification of a genuinely different example (Q7010 cameras, Q7021 privileged-account KRI) and comparisons with a new partner (Q7016 vs industry group, Q7033 MOA–BPA, Q7035 MOU–MSA, Q7047 audit vs risk assessment, Q7052 examination vs template self-assessment) were judged INDEPENDENT, the borderline ones noted per item. Drafter FLAGs not upheld as dependence: Q7029, Q7032, Q7038 (distinct reasoning). Explanation-teaching (Q7000/Q2474, Q7017/Q1473, Q7025 hours in stems, Q7028/Q5935, Q7044/Q4917) was not treated as grounds (standard.md). Cross-concept note: Q7045 (5.4-C20), Q7059 (5.6-C07) and KC Q1800 (5.5-C01) all state that acknowledgments record receipt, not compliance — different concept dimensions, so no same-concept family effect. No Pattern-P restatement found among the approved items.

## Accuracy
No key judged incorrect. Sources relied on, from reviewer knowledge and **not re-fetched in this review**: GDPR Art. 26 (Q7018) and Art. 83(5) (Q7042); PCI DSS Attestation of Compliance (Q7046); CompTIA SY0-701 objectives v5.0, 5.2 risk-register sub-bullets (Q7027, also in repo data). Everything else is AI judgement only (e.g. metadata journaling Q7005, fire-code egress Q7013, risk-based supervision Q7050, forward-as-attachment Q7057). Quality notes (not blocking): weak distractors in Q7001 (2), Q7009 (1), Q7021, Q7028 (1, 4), Q7044, Q7058.

## Per-item verdicts
| ID | Concept | Target | Reviewer level | Verdict |
|---|---|---|---|---|
| Q7000 | 3.4-C08 | understanding | understanding | approve |
| Q7001 | 3.4-C11 | understanding | understanding | approve |
| Q7002 | 3.4-C14 | understanding | understanding | approve |
| Q7003 | 3.4-C15 | foundational | foundational | revise |
| Q7004 | 3.4-C16 | understanding | understanding | approve |
| Q7005 | 3.4-C22 | understanding | understanding | approve |
| Q7006 | 3.4-C24 | foundational | foundational | approve |
| Q7007 | 3.4-C26 | foundational | foundational | revise |
| Q7008 | 5.1-C01 | understanding | understanding | revise |
| Q7009 | 5.1-C02 | understanding | understanding | approve |
| Q7010 | 5.1-C12 | foundational | foundational | approve |
| Q7011 | 5.1-C18 | foundational | foundational | revise |
| Q7012 | 5.1-C19 | understanding | understanding | revise |
| Q7013 | 5.1-C20 | understanding | understanding | revise |
| Q7014 | 5.1-C22 | foundational | foundational | revise |
| Q7015 | 5.1-C23 | understanding | understanding | approve |
| Q7016 | 5.1-C25 | understanding | understanding | approve |
| Q7017 | 5.1-C26 | understanding | understanding | approve |
| Q7018 | 5.1-C28 | foundational | foundational | revise |
| Q7019 | 5.2-C14 | foundational | foundational | approve |
| Q7020 | 5.2-C16 | foundational | foundational | approve |
| Q7021 | 5.2-C18 | foundational | foundational | approve |
| Q7022 | 5.2-C19 | understanding | understanding | approve |
| Q7023 | 5.2-C28 | understanding | understanding | approve |
| Q7024 | 5.2-C30 | understanding | understanding | approve |
| Q7025 | 5.2-C33 | foundational | foundational | approve |
| Q7026 | 5.2-C35 | understanding | understanding | approve |
| Q7027 | 5.2-C36 | foundational | foundational | approve_with_minor_edits |
| Q7028 | 5.3-C02 | foundational | foundational | approve |
| Q7029 | 5.3-C02 | understanding | understanding | approve |
| Q7030 | 5.3-C03 | understanding | understanding | approve |
| Q7031 | 5.3-C05 | understanding | understanding | approve |
| Q7032 | 5.3-C06 | understanding | understanding | approve |
| Q7033 | 5.3-C09 | understanding | understanding | approve |
| Q7034 | 5.3-C10 | foundational | foundational | revise |
| Q7035 | 5.3-C10 | understanding | understanding | approve |
| Q7036 | 5.3-C10 | application | application | revise |
| Q7037 | 5.3-C17 | understanding | understanding | approve |
| Q7038 | 5.3-C18 | understanding | understanding | approve |
| Q7039 | 5.4-C01 | understanding | understanding | approve |
| Q7040 | 5.4-C04 | understanding | understanding | revise |
| Q7041 | 5.4-C06 | understanding | understanding | revise |
| Q7042 | 5.4-C14 | foundational | foundational | approve |
| Q7043 | 5.4-C17 | foundational | foundational | revise |
| Q7044 | 5.4-C18 | foundational | foundational | approve |
| Q7045 | 5.4-C20 | understanding | understanding | approve |
| Q7046 | 5.5-C01 | foundational | foundational | revise |
| Q7047 | 5.5-C02 | understanding | understanding | approve |
| Q7048 | 5.5-C03 | foundational | foundational | revise |
| Q7049 | 5.5-C05 | foundational | foundational | revise |
| Q7050 | 5.5-C05 | understanding | understanding | approve |
| Q7051 | 5.5-C06 | foundational | foundational | revise |
| Q7052 | 5.5-C06 | understanding | understanding | approve |
| Q7053 | 5.5-C10 | foundational | foundational | revise |
| Q7054 | 5.5-C11 | understanding | understanding | approve |
| Q7055 | 5.5-C14 | understanding | understanding | approve |
| Q7056 | 5.6-C01 | understanding | understanding | approve |
| Q7057 | 5.6-C03 | foundational | foundational | approve |
| Q7058 | 5.6-C03 | understanding | understanding | approve |
| Q7059 | 5.6-C07 | foundational | foundational | approve |
| Q7060 | 5.6-C13 | foundational | foundational | revise |
| Q7061 | 5.6-C17 | foundational | foundational | approve |
| Q7062 | 5.6-C18 | understanding | understanding | approve |
