# Independent review: PBQ IMPROVE round 1 (r1)

Date 2026-11-09 · Reviewer: an independent AI agent that drafted none of these items. **This is an AI review. It is not SME review, and nothing here is human-verified.** Machine-readable verdicts, in the format `tools/replace_pbq.py` reads: `pbq-improve-r1-review.json`. Nothing was installed. No live data, `data/user/` or git state was touched.

## Verdicts

| PBQ | Verdict | Audit point fixed | Subitem map |
|---|---|---|---|
| PBQ-0004 | approve | yes (#1) | accept |
| PBQ-0005 | approve_with_minor_edits (3 edits) | yes (#5) | accept |
| PBQ-0006 → 2.3 | approve_with_minor_edits (1 edit) | yes (#2, superseded by the coordinator's re-target) | **revise before install** (T2) |
| PBQ-0008 → 5.3 | approve | yes (#3, the "retire and reuse the slot" alternative) | accept |
| PBQ-0045 | approve | yes (#6) | accept (unchanged) |
| PBQ-0058 | approve | yes (#4) | accept (one advisory) |

## Gate (check and dry-run, run from a temp cwd)

- `new_pbqs.check([item], {pid: subskills}, existing=<the other 76 live PBQs>)`: **PASS** for all 6.
- Dry run: `replace_pbq.replace()` ran for all 6 against scratch copies of `data/pbqs/`, `pbq_subskills.json` and `installed-pbqs.json`, using this review file. All 6 applied, with the edits below and `content_review` set to `independent_agent_reviewed`. The bank still holds 77 PBQs. A combined check of the 6 against the 71 untouched PBQs: **PASS**. I confirmed afterwards that the live files' modification times had not changed.
- Picking the same choice for every item of a match task scores at most 0.43 (PBQ-0005 T1 and PBQ-0008 T1).
- `mastery.validate_subitem_map` gives no errors on the staged map. It also gives no errors on the map with the PBQ-0006 change below, and all 14 of PBQ-0006's concepts stay evidenced after that change.

## Per PBQ

**PBQ-0004 (approve).**
- The exhibits are realistic: a 13-line controller export and requirements stated as goals, never naming the setting.
- Keys are correct:
  - Must change: W1 (PSK cannot revoke one person), W2 (TKIP), W3 (PMF optional), W4 (WPS is a second way to join, which breaks R4), W9, W10 and W12.
  - Keep: W5, W6, W7, W8, W11 and W13.
- Sources:
  - Wi-Fi Alliance WPA3 specification: PMF is mandatory with WPA3.
  - RFC 2865 §5.2: the RADIUS shared secret hides User-Password.
  - RFC 8907: TACACS+ obfuscates the whole packet body.
- The T3 rows that accept either "keep" or the current value are scored correctly. T3 reveals T1 only weakly (selecting every line T3 names scores 0.21 of T1).
- No concept was lost.

**PBQ-0005 (minor edits).** The inventory exhibit turns definitions into reading certificates. Wildcards cover one label only (RFC 6125 §6.4.3). Extended key usage follows RFC 5280 §4.2.1.12. The lab dates work (valid to 2026-12-01, needed for two weeks from 2026-11-09). T3's revocation, new key and pin-with-backup are correct. Edits:
1. `tasks[0].items[6].label`: "Signing the next release of the desktop installer" → "Signing the next release of the internal desktop installer, deployed only to company-managed PCs that trust the internal issuing CA". C5 comes from an internal CA, so for an installer shipped to customers, "None" would be defensible.
2. `tasks[0].explanations.sign`: "C5. Its extended key usage is code signing." → "C5. Its extended key usage is code signing, and the managed PCs trust its internal issuing CA."
3. `tasks[0].items[2].label`: "on a hosted web server" → "on a company-managed web server". "Hosted" suggests a third-party host, where putting the wildcard key there is arguable.

**PBQ-0006 → 2.3 (minor edit; the map must be revised).**
- Keys are correct:
  - SQL injection (CWE-89), stored XSS (CWE-79) and TOCTOU (CWE-367).
  - strcpy overflow (CWE-120), side loading and rooting.
  - VM escape (disclosed and fixed, so not a zero-day), end-of-life (EOL) and misconfiguration.
  - Malicious update.
- The Priority 1 set (V1, V9, V10) follows the written standard.
- V9 keyed only as misconfiguration and V10 as a malicious update: both accepted. Mapping V9 to 2.3-C08 is acceptable, because a public storage bucket is the classic cloud-specific weakness.
- Edit: `tasks[2].items[2].label`, "V6: rooted handhelds" → "V6: handhelds failing the integrity check". The old label states the T1 key.
- **Map change (coordinator, before merging into `pbq_subitems.json`).**
  - Set all T2 subitems V1 to V10 to `{"concepts": []}`. T2's choices show only reachability, so the task tests reading the remediation standard, not the vulnerability types. As mapped, misreading the standard (selecting V2, for example) records a miss on XSS, and all 10 subitems are labelled "advanced".
  - Set T3 V8 to level "application".
- The retired RAID/ALE concepts are still evidenced elsewhere (checked): PBQ-0028, 0029, 0076 and 0019.

**PBQ-0008 → 5.3 (approve).**
- T1 is real evidence analysis. Q2 "qualified" is right: the exception was remediated but not retested. Q5 is right: it is contradicted by the subservice section. Q3 and Q7 are right as "not covered": both are out of the report's scope.
- T2: K2, K3, K4 and K7 are the clauses that break VS3, VS4, VS5 and VS7. The four compliant clauses are correctly left out.
- T3 keys are correct: SLA credits, approving a subprocessor change, conflict of interest, a remediation plan, and rules of engagement.
- Accepted regression: 4.6-C24 ("somewhere you are") loses its only PBQ subitem evidence. I verified this. Every other 4.6 concept of the old PBQ-0008 is still evidenced.

**PBQ-0045 (approve).** I compared it with the live record: only the T1 prompt changed, and it now names both ORD and WMS. I recomputed the key: MTTR 3, MTBF 537, availability 99.44%, WMS MTTR 9.

**PBQ-0058 (approve).** The calendar-arithmetic task is replaced by a match on monitoring status that evidences 5.4-C20 and 5.5-C04, and the keys are correct. Advisory: the T1 O3 mapping to 5.4-C03/C04 (fines and sanctions) is loose. The choices test honest external reporting, and the consequences appear only in the feedback. It is acceptable at application level.

## Install notes for the coordinator

- Install with one `tools/replace_pbq.py REVISION REVIEW` per PBQ, using this review JSON.
- Apply the PBQ-0006 map change before merging `pbq-improve-r1-subitems.json`. Also update `pbq-subitems.reviewed.json`.
- Re-point the `test_pbq` numeric fixture, which uses the old PBQ-0006 T1.
- Then run `tools/regenerate_reports.sh`.
- Historical attempts are not regraded.
