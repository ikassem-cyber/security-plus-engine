# Acronym sense review: the 34 `needs_verification` rows

Date: 2026-11-08. Reviewer: an independent, read-only AI agent. This is not a human or SME review. The full per-row data is in `review-acronym-semantics.json`.

## What the flag means
In `acronym_coverage.py`, `needs_verification` is true when a row's inventory disposition is `ambiguous` or `unresolved` (22 + 12 = 34 rows). A second flag, `sense_confirmation_required`, is true when the term is in `COLLISION_TERMS`. The expansions come from `src/security_plus_engine/data/sy0_701_acronyms.json`, which follows the agent transcription in `docs/sources/sy0-701-v5-acronyms.tsv`.

## Primary source
The official SY0-701 PDF is **not** in the repository. There is no `*.pdf` file, and `tests/test_coverage.py` re-extracts only when `SY0701_PDF` is set. That means I could not check anything against the primary source offline. Every judgement below comes from AI knowledge, applied to the repo's transcription.

## Counts
| Result | Rows |
|---|---|
| Reviewed | 34 |
| Mapping and sense correct | 31 |
| Mapping incorrect or weak | 3 (ACR-239, ACR-141, ACR-189) |
| Rows whose credited evidence uses the wrong sense | 1 (ACR-239: 6 items/lessons) |
| Rows with evidence-attribution artefacts (another sense mentioned only as a contrast) | 4 (ACR-141, ACR-142, ACR-188, ACR-189) |

## Rows needing correction
1. **ACR-239 SAN (Storage Area Network): defect.** Every lesson and item credited to this row uses *Subject Alternative Name*: 1.4-C35, 1.4-C36, 1.4-C43, Q0356, Q0338 and Q0354. The storage sense is never taught.
   - Root cause: `ALIASES["SAN"] = ["subject alternative name"]` is keyed by term, so it applies to both SAN rows.
   - Fix: key aliases per `entry_id`, then re-run the audit. This row should then fail its `apply` gate.
   - Then add storage-area-network content and replace the weak 3.4-C11 (capacity planning) link.
2. **ACR-141 MAC (Media Access Control): remap.** Move the row from 3.2-C16 (802.1X) to 3.2-C30 (Port security), and optionally 4.1-C07. Two evidence entries are other senses mentioned only as contrasts: 1.2-C08 (mandatory access control) and Q2333 (message authentication code).
3. **ACR-189 PAM (Pluggable Authentication Modules): remap.** 4.1-C27 covers wireless/EAP protocols. Linux PAM fits better with 4.6 authentication/MFA or with 4.1 OS hardening. Note AN-23 also links 4.6-C36, which is the *privileged* access management sense.
4. **Attribution clean-up (tool, not content):**
   - ACR-142: remove 1.2-C08 from `taught_in`.
   - ACR-188: remove Q2255 and Q2256 (both are Pluggable PAM items).
5. **Wording gaps (low priority):**
   - **ACR-162 MTTR:** the official wording "Mean Time to Recover" never appears; the repo only says "mean time to repair". Add it to 5.2-C32.
   - **Printed expansion never shown:** DMARC, FIM, FTPS, SFTP, ISO, RFID and SHA. The repo uses the correct standard expansions throughout, but never shows the official list's printed wording.
   - **ACR-039 CMS:** the abbreviation is never taught. CMS also appears as Cryptographic Message Syntax in Q2345, AN-49 and AN-50. That use is correct in context and not counted, but a disambiguation note would help.

No other item uses a wrong sense. In particular:
- No item treats a CVE as a score.
- No item writes "rule-based (RBAC)".
- No item calls FTPS SSH-based.
- The ISO, URL, CTM and SHTTP rows are handled correctly.
