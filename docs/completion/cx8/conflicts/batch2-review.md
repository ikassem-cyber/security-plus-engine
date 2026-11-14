# Independent review: CX-8 source-conflict batch 2

- Date: 2026-11-09. The reviewer is an independent AI agent. It did not draft `batch2.md`, `batch2-revisions.json`, the lessons or the verification records. **This is an AI-agent review, not SME or human verification.**
- Machine-readable verdicts are in `batch2-review.json`. Its `items[]` section uses the `tools/apply_revisions.py` format and covers Q0978 and Q3012. The other sections are `curriculum_review`, `no_change_review`, `status_corrections_review` and `content_revisions_override`.
- Nothing was applied. No scratch-copy application or test run was done for this review; only `apply_revisions.plan()` was run, in memory.

## 1. Sources re-fetched

- **PDFs and RFC.** These were fetched by curl into a fresh scratch directory and the PDFs were text-extracted with `tools/pdf_text.py`. Each sha256 is identical to the adjudicator's: SP 800-63B-4, 800-34r1, RFC 4949, 800-12r1, 800-52r2, 800-39, 800-145, 800-144, 800-100, NISTIR 8286 and 800-209. SP 800-61r2 is `b1c5ead0632dcfb9`; the adjudicator gave no hash for it. Every quoted primary-source sentence in batch2 §1 was found in the re-fetched text.
- **SP 800-63B-4 details confirmed.** §3.1.1.2: a minimum of 15 characters for a single-factor password; 8 when the password is only part of MFA; verifiers SHOULD permit at least 64; and the verifier "SHALL verify the entire submitted password (e.g., not truncate it)". A.1: "Many attacks … are not affected by password complexity and length". A.2: "a primary factor".
- **CSRC glossary.** The pages for IoC, information/data steward, attestation (ISO/IEC 17000:2020), risk analysis/assessment, situational awareness, machine-readable, snapshot and custodian all return 200. The seven claimed 404 pages are confirmed 404.
- **Professor Messer SY0-701 pages (3.4, 2.4, 5.1, 2.5, 4.6).** The full transcripts were fetched with curl, so the quotes no longer depend on the 125-character summariser. Every S3/S9/S10/S11/S21 quote is verbatim. **New finding:** the 5.1 page also says the custodian/steward "is often the person who will be responsible for determining what particular user has access to exactly what type of data".

## 2. Verdicts

| Case | Verdict | Reason / exact edit |
|---|---|---|
| Q0978 (explanation) | approve | Matches §3.1.1.2 and A.2, and now explains the key. All option explanations are consistent. |
| Q3012 (explanation) | approve | "a primary factor" matches A.2. The truncation and 64-character claims in option 1 are confirmed. |
| 4.6-C25 definition | approve | The comparative claims elsewhere in the lesson ("Length dominates" against complexity) are supported by A.2 and A.3. |
| 3.4-C15 cue | approve | The competing CPU reading appears in SY0-701 prep under the same "Testing" heading. All 9 items use the testing context. |
| 2.4-C39 | approve_with_minor_edits | No source uses the term itself, so the reading should be attributed. Explanation: replace "The term is also used when the attack itself has been published or documented by someone else: … or a researcher, partner or the attackers report the breach." with "Widely used SY0-701 study material also reads this indicator as the attack itself being published or documented by someone else: the organization's stolen data appears on a leak site or public server, or a researcher, partner or the attackers themselves disclose the breach." Definition: append "; also read as the organization's own breach or stolen data being published or documented by outsiders." The cue is approved as proposed. |
| 5.1-C30 | approve_with_minor_edits | The proposed replacement misconception ("Custodians decide who gets access" is false) is contradicted by Messer 5.1. Use instead: `"The custodian has the final say on access." The owner stays accountable for access decisions; a custodian or steward may handle access requests or assign labels when the owner delegates that, but works within the owner's rules.` Cue: `Usage of 'steward' varies: NIST uses 'information owner/steward' for the official with authority over the information, and some Security+ prep material says the custodian/steward often decides who can access data; follow the role the scenario describes.` Q2708, Q4758 and the other 5 items stay correct. |
| 2.5-C13 | approve | SP 800-52r2 and Messer 2.5 are confirmed. |
| 4.6-C14 cue | approve_with_minor_edits | The proposed cue's causal claim is not stated in any source, so use the RFC's own wording: `Older ISO 7498-2 / RFC 4949 terminology calls a policy of global rules imposed on all users, usually comparing sensitivity labels, 'rule-based', so some sources describe MAC as rule-based; on SY0-701, labels and clearances point to MAC, and administrator-set conditions (ACLs, time windows) applied to every request point to rule-based.` |
| No change: 3.1-C01, 3.1-C27, 3.3-C06, 3.3-C16, 3.4-C19, 5.1-C26, 5.2-C16, 5.4-C08, 5.6-C08 | approve | None is wrong for SY0-701. Each source quote was confirmed. |
| 5.5-C01 | approve | Add the ISO/IEC 17000 source; the quote is confirmed. |
| 5.2-C35 | approve_with_minor_edits (non-blocking) | Not wrong, but misconception[0] flatly denies the CNSSI "Synonymous with risk analysis". Append the cue: `Some glossaries (CNSSI 4009) treat risk analysis and risk assessment as synonyms; SY0-701 lists them separately, so treat analysis as the likelihood-and-impact step within the assessment.` |
| Status changes: 1.2-C37, 2.4-C39, 2.5-C13 (to PARTIAL); 4.6-C25 (to VERIFIED after its edit) | approve | — |

## 3. Learner-evidence impact

- **Q0978 and Q3012.** Only `explanation` changes. `content_fingerprint` (stem, options and key) is identical before and after. `plan()` reports 2 applicable and 0 errors, and all fixed fields are unchanged. **No `content_revisions` override and no invalidation are needed.**
- **Curriculum edits.** None of them changes any assessed item.
