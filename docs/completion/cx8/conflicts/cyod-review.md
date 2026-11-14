# Independent review: CX8-CYOD batch (4.1-C20)

- Date: 2026-11-09. The reviewer is an independent AI agent that did not draft `cyod.md` or `cyod-revisions.json`. **This is an AI-agent review, not SME or human verification.**
- Machine-readable verdicts are in `cyod-review.json`, in the `tools/apply_revisions.py` review format (`items[]` with `question_id`, `verdict`, `issues`, `edits`). The extra sections are `content_revisions_override` and `curriculum_review`.
- Nothing was applied to the repository. Simulations ran only in a scratch copy, with `data/user/` excluded.

## 1. Sources checked independently

| Source | What it says about CYOD | How it was accessed |
|---|---|---|
| NIST SP 800-124 Rev. 2 (May 2023), §5.1.3.3, PDF p. 46 (printed pp. 36–37) | "A choose your own device (CYOD) device is purchased by an employee for personal use but selected from a list of devices provided by the enterprise…"; the organization can limit hardware supply-chain risk through EMM/MTD agents; "Device ownership status: Employee". COPE: "Device ownership status: Organization". | Re-fetched by curl. The sha256 (4f6c8584…9b55c8f) is identical to the adjudicator's. Quotes and sections confirmed. |
| Professor Messer, SY0-701 video "Securing Wireless and Mobile" (4.1); his SY0-601 page "Mobile Deployment Models" | SY0-701: CYOD "is still a corporate-owned device" and the user chooses "what type of corporate-owned device they would like to receive". SY0-601: "the organization purchases that device for you". | Fetched with WebFetch. This is a widely used Security+ source but not an authoritative one. |
| CompTIA SY0-701 objectives v5.0 | Lists the term only. | Taken from the adjudicator's local copy, not re-checked. |

The conflict is real. NIST says the employee owns the device, while mainstream Security+ exam prep says the company owns it. The adjudicator had marked the Security+ prep claim as "unverified"; it is now verified for one major source. Every source agrees on the defining feature: the employee chooses from a list of devices the organization has approved.

## 2. Ruling

The adjudicator's ruling is **approved**: the employee chooses from an organization-approved list, and ownership varies by program. It is technically defensible and fits SY0-701 objective 4.1. Items should not key on who owns a CYOD device unless the scenario states it. The lesson should also warn learners that exam prep usually assumes the company owns the device. That warning is the one minor edit below.

## 3. Items (all 9 approved)

| Item | Verdict | Notes |
|---|---|---|
| Q0916 | approve | The new stem tests the feature all sources agree on. Key 1 ("The organization") is uniquely correct under every source, and there is no cue. **Prior evidence must be invalidated** (see §4). Under the old stem, the "wrong" answer "The employee" was correct per NIST, so old attempts are unfair in both directions. |
| Q0865 | approve | The CYOD distractor rationale now rests on the restricted list and the lack of data separation, which holds under either ownership reading. |
| Q0869 | approve | Ownership is tied to the scenario. |
| Q0870 | approve | The old rationale was contradicted by NIST. The new one ("paying is not a security advantage") holds under both readings. The key matches NIST. |
| Q0914 | approve | The CYOD ownership statement is now scoped to programs where the company buys the device. |
| Q4436 | approve | The key does not depend on ownership. All four rationales are consistent. |
| Q2484 | approve | Only `explanation` changes. The hard-bank consistency test passes. |
| Q5429 | approve | The wipe decision rests on the ownership the scenario states. |
| Q6211 | approve | The explanation is scoped to this program. |

The `tools/apply_revisions.plan()` dry run found 9 items applicable and 0 errors. In every item, question_id, concept_id, purpose, domain, objective_id, correct_answer and options are unchanged, and each `before` record still matches the live bank. Only Q0916's content fingerprint changes (8e867f67050e73b6 → 8dccf8eb3aea6b37).

## 4. Q0916 `content_revisions` override: required

Add this entry to `src/security_plus_engine/data/content_revisions_overrides.json` under `overrides`:

```json
"Q0916": {"invalidates_prior_evidence": true,
  "reason": "Stem-only revision changed what the unchanged key asserted: the old stem asked who usually owns a CYOD device (keyed 'The organization'), a contested claim (NIST SP 800-124r2 §5.1.3.3: employee-purchased); the new stem asks who sets the approved model list. Old attempts are exposure only.",
  "reviewer": "Independent reviewer, docs/completion/cx8/conflicts/cyod-review.md, 2026-11-09; AI-agent review, not SME/human verification"}
```

There are two blocking prerequisites:

1. `tools/seed_content_revisions.py` scans only `docs/completion/{final-run,mastery-repair}/revisions-*.json`. With the batch at `cx8/conflicts/cyod-revisions.json`, adding the override makes the seed step **abort**. To fix this, apply the batch from `docs/completion/mastery-repair/revisions-cx8-cyod.json`, with its review in `review-revisions-cx8-cyod.json`; this was verified in simulation and the seed produced the Q0916 row as expected. The alternative is to extend `BATCHES` and the globs in the tests.
2. `tests/test_codex_fixes.py::test_reviewed_overrides_are_applied_to_the_ledger` fixes the override set at exactly 7 entries. Add Q0916 to that set and to the test's stem-only tuple. In simulation this was the only failing test.

The other 8 items are explanation-only, so no override is needed for them.

## 5. Lesson proposal (4.1-C20): approve_with_minor_edits

All the `from` values match the live file. Keeping `definition_basis: official_term_only` and the caveat is correct. Make one edit to the adjudicator's new `exam_cues[1]`:

- from: `Ownership in CYOD comes from the scenario or policy, not the acronym.`
- to: `Ownership in CYOD comes from the scenario or policy, not the acronym: widely used Security+ prep material describes CYOD devices as company-owned, while NIST SP 800-124 Rev. 2 describes employee-purchased ones.`

PBQ-0057 needs no change; rewording it is optional.

## 6. Tests (scratch copy, temp cwd)

The following passed with the batch, the lesson, this edit and the override all applied: test_hard_bank, test_answer_cues, test_question_integrity, test_apply_revisions, test_objective_modules, test_content_independence, test_curriculum, test_question_bank, test_independence_gate, test_content_audit, test_lesson_overlap_tool and test_question_identity. test_codex_fixes failed one test, as expected (see §4). The **full suite was not run.**
