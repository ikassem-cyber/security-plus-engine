# gap-5.1-C20-r1 — independent review (Q7190, Q7191)

**AI review, not SME review.** Independent AI agent; did not draft these items. Nothing is human_verified. Machine-readable verdicts: `docs/completion/staged/gap-5.1-C20-r1-review.json` (fields `verdict`, `edits`, per-item reviewer `evidence_level`, consumed by `tools/new_items.py install` / `tools/mr_install.py`). The staged file, bank and `data/user/` were not modified; nothing was installed.

## Gate
`PYTHONPATH=src python3 tools/new_items.py check docs/completion/staged/gap-5.1-C20-r1.json` from a temp cwd: **passed: true**, item_problems {}, batch_problems [], same_concept_key_warnings {}. Advisory similar_items Q7190→Q1487, Q7191→Q1467 (shared vocabulary; judged below). Dry run of the installable set (Q7190 alone) through `check()`: passed true, no problems.

## Verdicts
| Verdict | Count |
|---|---|
| approve | 1 (Q7190) |
| approve_with_minor_edits | 0 |
| revise | 1 (Q7191) |
| reject | 0 |

Installable: **Q7190** (the batch allows at most one).

## Evidence level
| ID | Target | Classifier | Reviewer | Agreement |
|---|---|---|---|---|
| Q7190 | understanding | application | understanding | yes |
| Q7191 | understanding | application | understanding | yes |

Per-level agreement: understanding 2/2. The classifier's "application" rating is not upheld for either: both ask the learner to explain why a stated inference is wrong, with no situational decision. **Q7190 genuinely tests understanding** (source-vs-scope boundary of the concept). Q7191 is also understanding-level but fails on independence. No demand override is needed (`allow_demand` includes application).

## Independence findings (Rule B, conservative Pattern-P ruling)
Existing 5.1-C20 items read in full (read-only, live bank): Q1467, Q1487, Q2695, Q2696, Q3744, Q4750, KC Q1522; also Q4751 (5.1-C21), Q2987 (5.4-C12), Q2686/Q1489 (5.1-C12), and the rejected Q7013/Q7152 reviews.

- **Q7190 — INDEPENDENT.** Every existing label item (Q1467, Q1487, Q1522, Q3744) reasons "narrow area → local/regional"; Q7190 requires rejecting that cue because the rule is self-imposed, so recalling those keys leads away from the key. The "Internal = organization's own" distractor explanation in Q1467/Q1522 teaches the fact, which standard.md says is not grounds for grouping. Pattern P examined: the stem names "local/regional" and a one-city reach but restates no existing setup (no existing stem has a self-imposed rule), and no existing key answers it. Q2695/Q2696/Q4750 concern external rules only; Q4751 contrasts geography vs sector, not source.
- **Q7191 — FLAGGED → GROUPED with Q4750 (revise).** Q4750: "why does meeting every national law still leave gaps?" → "states or cities can add rules in their area". Q7191: "why does checking state privacy laws still leave gaps?" → "city and county rules can still apply". Same assessment shape and near-equivalent key; with weak distractors, recalling Q4750's key answers it. The alarm-permit/building-code examples add facts, not distinct reasoning. Ambiguous at best, so it stays grouped (no extra credit).

## Accuracy
No key judged incorrect. Q7190 relies on SY0-701 objective 5.1 listing Local/regional under "External considerations" (`sy0_701_coverage.json`; curriculum definition of 5.1-C20). Q7191 claims (city/county alarm permits; locally adopted building codes affecting locks; PCI DSS is an industry standard from the PCI SSC) are from reviewer knowledge, not re-fetched. Other points: AI judgement only.

Quality notes (non-blocking for Q7190): the stem phrase "no law or contract requires it" makes the key fairly evident, and distractors A/B are weak; "medium" is at the easy edge. Q7191 distractors A and D are implausible.

## Outcome for the gap
Q7190 fills the second independent understanding-level item for 5.1-C20 (subject to install). Q7191 should not be installed.
