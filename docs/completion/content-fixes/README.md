# Content fixes, 2026-11-12 (batch v1 APPLIED with revision rows)

**Update (multi-hour session, 2026-11-12):** six corrections were APPLIED through `tools/apply_revisions.py`, which now
writes a content-version row for each (refactor V1, `src/security_plus_engine/content_versions.py`). Files:
`batch-v1-2026-11-12.json` (before/after, reason, sources per item, applied outcome) and `review-v1-2026-11-12.json`.

| Item | Change | Revision row | Effect on past answers |
|---|---|---|---|
| Q6822 | explanation (tokenization overclaim) | display-only | none (credit kept) |
| Q1388 | option 4 reason (standing access) | display-only | none |
| Q2425 | explanation (segmentation overclaim) | display-only | none |
| Q3110 | option 4 reason (LDAPS/StartTLS) | display-only | none |
| Q3780 | option 3 made explicitly offensive + reason | graded, invalidating | earlier answers become historical practice (schedule only, no current mastery credit; owner OQ-1) |
| Q3352 | prompt states the policy's exception process; option 2/4 reasons + explanation | graded, invalidating | as Q3780 |

Verification evidence (AI only, NOT SME): coordinator checked each changed claim against primary sources (PCI SSC
Tokenization Guidelines text extracted locally; RFC 4513 §3; NIST CSRC glossary 'least privilege' and 'blue team';
MITRE ATT&CK M1030); independent read-only Codex review `docs/completion/codex/advisory-v1-20261112-result.md`
accepted five and asked for a Q3110 correction (ADV-06), whose suggested wording was adopted. A first apply attempt was
rolled back byte-for-byte (writer fingerprinted raw JSON instead of loaded questions; fixed, bank-wide test added).
Q5124 / Q5233 objective remapping is NOT applied (it moves mastery attribution: owner decision).

---

## Original staging note (kept for history)


Source: an advisory Codex content spot-check of a seeded, stratified sample of 60 assessment items
(`docs/completion/codex/advisory-content-20261112-result.md`). It is AI review and not SME verification.

Result: 59 keys CORRECT, 1 DEBATABLE (Q3780), 0 WRONG. Five findings, each with a staged correction or a note:

| Item | Finding | Staged correction | Effect if applied |
|---|---|---|---|
| Q6822 | ADVC-01 (high): the explanation said tokenization "helps only for systems that never see the real card number" | Explanation reworded; the key is unchanged | display only: needs a display revision row, prior evidence stays |
| Q1388 | ADVC-02 (medium): option 4's reason said standing access "over-grants rights" | Option 4's reason reworded | display only |
| Q3780 | ADVC-03 (medium): option 3, port scanning, is also a defensive activity | Option 3 made explicitly offensive, and its reason reworded | graded content: old answers become `superseded_version` (owner OQ-1) |
| Q5124 | ADVC-04 (low): the question fits objective 4.8 better than 2.1 | none staged (remapping is an owner decision) | - |
| Q5233 | ADVC-05 (low): the question fits objective 4.8 better than 2.4 | none staged | - |

**Why these were not applied overnight.**
- Every content change must have a row in `data/content_revisions.json`, or the integrity check
  (`tools/content_baseline.py --check`, `tests/test_round13.RevisionIntegrityTests`) fails.
- No content tool writes those rows yet; that is open finding MODES13-01, part of the evidence-refactor design.
- Writing the rows by hand is exactly the integrity risk the refactor is meant to remove.

**To apply, after owner approval:**
1. Get an independent review of the staged wording.
2. Apply it with `tools/apply_revisions.py`, or a tool that also writes the revision row.
3. Add the matching revision rows.
4. Run `tools/content_baseline.py --check`, then regenerate the baseline.
5. Run all suites.

**What the sample suggests (an extrapolation, not a measurement).** About 1 in 60 sampled items had a factually
overstated explanation, and about 2 in 60 had a questionable distractor reason. No wrong key was found in the sample.
This is too small a sample to bound the bank-wide error rate tightly. A larger review pass is a candidate next
milestone.

## Second pass: 100 hard items (seed 202611122, stratified by domain, excluding the first sample)

Result: `docs/completion/codex/advisory-content-hard-20261112-result.md` (snapshot `snap-advh-20261112`). 99 keys
CORRECT, 1 DEBATABLE (Q3352), 0 WRONG. No cue or objective-fit problems were found.

Proposed corrections are NOT yet staged as edits. They need the same approved procedure as the first pass.

| Item | Finding | Suggested correction (reviewer's) |
|---|---|---|
| Q2425 | high: the explanation says segmentation means "a compromise elsewhere cannot reach it and a compromise of it cannot spread" | Replace the absolute claim: segmentation limits access and lateral movement to the required connections. The key (3) is unchanged. |
| Q3110 | medium: option 4's reason says blocking TCP 636 forces traffic onto "the unprotected port" (LDAP on 389 can use StartTLS) | Blocking 636 stops implicit-TLS LDAP but leaves the clear-text binds on 389 as they are, so it does not enforce encryption. The key (3) is unchanged. |
| Q3352 | medium: the keyed option leaves existing high findings open under a policy of "no open high-severity findings", which makes it debatable | State in the prompt that the policy allows approved, time-limited exceptions for existing findings |

Across both passes there were 160 items, with 0 wrong keys, 2 overstated explanations, 3 questionable distractor or
scenario wordings, and 2 objective-fit notes. This is AI review only.
