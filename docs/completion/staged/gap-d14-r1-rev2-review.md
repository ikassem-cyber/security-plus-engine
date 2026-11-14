# gap-d14-r1-rev2 — independent re-review (11 revised items)

**AI review, not SME review.** Same reviewer and standard as `gap-d14-r1-review.md`. Machine-readable: `gap-d14-r1-rev2-review.json` (verdict, edits {field, from, to}, reviewer `evidence_level`). Nothing installed; staged file and bank not modified.

## Gate
`PYTHONPATH=src python3 tools/new_items.py check docs/completion/staged/gap-d14-r1-rev2.json` (temp cwd): **passed true**, item_problems {}, batch_problems [], no same-concept key warnings. Advisory similar_items: Q6835→Q5443/Q0559, Q6848→Q4553. Dry run with the Q6848 edits: passed true.

## Verdicts
| Verdict | Count |
|---|---|
| approve | 10 |
| approve_with_minor_edits | 1 (Q6848) |
| revise | 0 |
| reject | 0 |

Evidence level agreement with target: 11/11 (understanding 6/6, application 5/5). Q6807 is now a genuine application decision, and Q6848 a genuine understanding item.

## Independence
Every existing same-concept item was re-read. All nine r1 conflicts are resolved: each redraft keys a different decision, and recalling the conflicting item's key now points to a distractor (e.g. Q6835: serial completeness is distractor A; Q6809: 'microwave penetrates' points to A/D). Drafter notes on Q6835→Q5443/Q0559 verified: the overlap is shared vocabulary only. **Q6848→Q4553: partly upheld.** The stem restates Q4553's setup ('permissions allow, SELinux blocks web server'), and D was the only label-based option, so Q4553's key alone answered it (a Pattern-P/clue risk). The edit replaces distractor B with a label-based alternative, so the mv/cp label-inheritance point decides. Q6804 vs Q2354 (gateway bypass) and Q6840 vs Q3634 (other concept) were checked and judged independent.

## Accuracy
No key is incorrect. Sources were named from reviewer knowledge and not re-fetched: NIST SP 800-88 Rev. 1 (degaussing is ineffective on flash, Q6835); FIRST CVSS v3.1 environmental security requirements (Q6839); EMVCo payment-token domain restriction (Q6821); SELinux context behaviour of mv vs cp (Q6848). Everything else is AI judgement.

## Per-item
| ID | Concept | Target | Reviewer level | Verdict |
|---|---|---|---|---|
| Q6804 | 1.2-C15 | understanding | understanding | approve |
| Q6807 | 1.2-C21 | application | application | approve |
| Q6809 | 1.2-C31 | application | application | approve |
| Q6814 | 1.3-C02 | understanding | understanding | approve |
| Q6817 | 1.4-C05 | application | application | approve |
| Q6821 | 1.4-C21 | understanding | understanding | approve |
| Q6835 | 4.2-C08 | application | application | approve |
| Q6839 | 4.3-C21 | understanding | understanding | approve |
| Q6840 | 4.3-C23 | understanding | understanding | approve |
| Q6848 | 4.5-C15 | understanding | understanding | approve_with_minor_edits |
| Q6859 | 4.7-C14 | application | application | approve |
