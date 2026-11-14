# PBQ IMPROVE round 1 (r1): staged replacements for the 6 IMPROVE PBQs

Date 2026-11-09 · Drafter: W-PBQ2, an AI agent · Status: **agent_draft, not reviewed, not installed**. Nothing live
changed: no file under `src/security_plus_engine/data/`, no `data/user/` access, no git writes. Source audit:
`docs/completion/pbq/audit.md` (71 OK, 6 IMPROVE).

Files (this folder):

- `pbq-improve-r1.json`: the 6 revised PBQ records (same IDs) plus task-level `subskills`. It uses the
  `tools/new_pbqs.py` staged format.
- `pbq-improve-r1-subitems.json`: subitem→concept map with levels, in the `pbq_subitems.json` format. It covers every
  scored subitem of every task, and each entry replaces that PBQ's entry.

All content is original (fictional organizations, example domains and documentation IP ranges); none is copied from
commercial PBQs. Every record has `content_review.status = agent_draft` and `independently_verified = false`.

## Gate result

The gate is the exact `tools/replace_pbq.py` check: `new_pbqs.check([item], {pid: subskills}, existing=<the other 76 live
PBQs>)` for each PBQ, plus a combined run of all 6 against the 71 untouched PBQs:

```
PBQ-0004: PASS   PBQ-0005: PASS   PBQ-0006: PASS   PBQ-0008: PASS   PBQ-0045: PASS   PBQ-0058: PASS
combined (6 vs 71 others): PASS
subitem map (mastery.validate_subitem_map + every scored subitem present + no unevidenced concept_ids): PASS
note (pre-existing, unchanged): PBQ-0045 concept 3.4-C25 has no subitem evidence (already true in the live map)
GATE PASS
```

Also checked:

- Audit heuristics. Picking the same choice for every item of a match task scores at most 0.43 (PBQ-0005 T1 and
  PBQ-0008 T1); the previous worst was 0.50. No match task is one-to-one, so no last answer follows by elimination.
  No multi-select solution is every choice.
- Dry run of `replace_pbq.replace()`, in a scratch copy of the repo only, with a scratch stub verdict. The stub is
  labelled DRY-RUN and is **not a review**. All 6 replacements applied, and the staged subitems were merged into the
  copy's `pbq_subitems.json`. The PBQ, mastery and content tests then ran on that copy from a temp cwd (see
  "Dry-run test results").

## Per PBQ: what changed and why

### PBQ-0004 Wireless and AAA (4.1, 3.2): audit #1, high

- **Exhibits added.** Exhibit 1 states 7 wireless requirements as goals, for example "disabling one leaver must not
  affect anyone else" and "no one outside may disconnect clients by forging management frames". It does not name
  settings. Exhibit 2 is a 13-line draft controller configuration: security mode, cipher, PMF, WPS, VLAN, MAC
  filtering, client isolation, RADIUS server and shared secret, and management access.
- **T1 replaced** (it was a 2-item SSID match that the constraint text answered). It is now a multi-select: "select
  every line that must change". 7 lines must change (W1 PSK, W2 TKIP mixed, W3 PMF optional, W4 WPS, W9 isolation
  off, W10 guest on the clinical VLAN, W12 weak reused RADIUS secret) and 6 comply. No requirement names the setting,
  so the learner has to know that individual revocation needs 802.1X, that forged deauthentication is stopped by PMF,
  and that WPS is a second way to join.
- **T3 replaced** (it was a recall checklist). It is now "choose the value to configure for each setting" with a
  'Keep the current value' option. Three of its 8 items need no change, which limits what T3 reveals about T1:
  selecting every line T3 names scores 21% of T1.
- **T2 kept** (TACACS+/RADIUS/LDAPS); only the wording was tied to the scenario.
- Points went from 8 to 11 (4/3/4). Difficulty is now hard. New `competency` is `secure_protocols`. Concept 3.2-C02
  (security zones, guest VLAN) was added. These are the bank's only PBQ evidence for 4.1-C22/C24/C25/C26/C27.

### PBQ-0005 Certificates (1.4): audit #5, medium

- **Exhibits added.** Exhibit 1 is a certificate inventory of 5 certificates: a SAN certificate whose key has been
  exposed, a spare wildcard, a self-signed lab certificate, an expired single-name certificate and a code-signing
  certificate. Each shows its SAN list, issuer, validity, EKU and notes. Exhibit 2 shows the mobile app's pinning
  settings: one leaf-key pin, no backup pin.
- **T1 replaced** (it was six definition look-ups). The learner now reads the inventory and picks the certificate
  that can serve each of 7 needs from today, or "None: new or renewed". Each explanation says why every other
  candidate fails: one-label wildcard scope, the .net name outside the wildcard, expiry, a policy ban on wildcards on
  the payment gateway, EKU, and self-signed trust.
- **T2 kept** (enrollment order). The ACME aside was removed from the prompt, as the audit asked.
- **T3 new** (multi-select): contain the key exposure without breaking the app. The required actions are: revoke the
  certificate (CRL/OCSP), use a new key and a new CSR, and ship a pin update with a backup pin. The wrong options are:
  reuse the old CSR, swap in the wildcard, remove the certificate without revoking it, and extend its validity.
  Stapling and pinning are now tested by applying them, not by naming them.
- Points went from 9 to 13 (6/3/4). Difficulty is now hard. 1.4-C33 was dropped because no subitem tests it, and
  1.4-C02 was added.

### PBQ-0006 → objective 2.3 (rebalance; audit #2 superseded by the coordinator's re-target)

- **New scenario, same ID** (the RAID/ALE prototype is retired). Brackwater Freight's findings worksheet has 10
  findings, with a code exhibit showing string-built SQL, unencoded HTML output, a TOCTOU check/sleep/copy running as
  root, and a firmware `strcpy` into a 32-byte buffer. The rest of the worksheet comes from MDM, a cloud posture scan,
  vendor advisories and the asset inventory.
- T1: classify each finding by type from its evidence (10 items, 15 choices). The distractors were chosen to test
  distinctions: zero-day vs a disclosed VM escape, legacy vs end-of-life, memory injection vs buffer overflow.
- T2: apply a written remediation standard (internet-exploitable without sign-in, or actively exploited). Select the
  THREE Priority 1 findings: SQLi, the public bucket and the backdoored update.
- T3: choose the best remediation for 5 findings, including compensating controls for the end-of-life system where
  no patch will ever come.
- This is the bank's first PBQ with 2.3 as its primary objective. Its 14 2.3 concepts are all evidenced (before
  this, five 2.3 concepts had PBQ evidence).
- Loss: the old SLE/ALE, hot/warm/cold and UPS/generator subitems leave. They remain evidenced by PBQ-0028, PBQ-0029
  and PBQ-0076 respectively. RAID was off-blueprint anyway.

### PBQ-0008 → objective 5.3 (rebalance; audit #3 'retire and reuse the slot')

- **New scenario, same ID** (the 4.6 definition-matching prototype is retired; it duplicated PBQ-0018 and
  PBQ-0043). A hospital assesses a SaaS vendor using four artefacts: the hospital's vendor standard, the vendor's
  questionnaire, an independent assessment report excerpt (exceptions, a subservice-organization section, a scope
  note) and the draft MSA clauses.
- T1: compare each questionnaire answer with the report: corroborated, contradicted or qualified, or not covered.
  This is evidence analysis: the "no subprocessors" answer is contradicted by the report's subservice section, and
  the 72-hour notification answer is out of the report's scope and conflicts with the draft MSA.
- T2: select every draft clause that must change under the standard: notification time, audit rights,
  subprocessor approval, and data retention at termination. The four compliant clauses are also listed.
- T3: post-go-live vendor-monitoring events: an SLA miss, a subprocessor change, a conflict of interest, a new
  exception, and the hospital's own test (rules of engagement).
- This is distinct from PBQ-0021, which picks the agreement type and generic due-diligence actions.
- Loss: 4.6-C24 (somewhere you are) now has no PBQ subitem evidence. Every other 4.6 concept of the old PBQ-0008 is
  still evidenced by PBQ-0018, 0030, 0043 or 0050.

### PBQ-0045 BIA reliability (5.2, 3.4): audit #6, quick fix

- The T1 prompt is now "Calculate the reliability figures for the online ordering system (ORD) and the warehouse
  management system (WMS)...". Nothing else changed: key, points and subitem map are unchanged.

### PBQ-0058 Compliance calendar (5.4, 5.5, 5.3): audit #4, medium

- **T1 replaced.** The five YYYYMMDD date fields (calendar arithmetic, unmapped) are gone, along with the
  weekend-roll-forward constraint. The exhibit gains a "Monitoring status" column, and T1 becomes a match: "the
  action that BEST brings each obligation back into compliance". The five cases are an aging audit finding with no
  owner, an audit firm proposing to sign a self-assessment, a proposed false regulator certification, 38
  outstanding AUP acknowledgements, and a vendor withholding its independent report. Each has distractors.
- T1 now evidences 5.4-C20 (compliance monitoring) and 5.5-C04 (self-assessments), the two concepts the audit
  flagged, plus 5.4-C03/C04 (fines, sanctions) and 5.3-C02 (right-to-audit), which were added to `concept_ids`.
- **T2 kept** as is. Points stay at 10 (5/5).

## Rebalance (bank size unchanged at 77)

| | Before | After |
|---|---|---|
| PBQs by primary domain D1/D2/D3/D4/D5 | 9/9/16/33/10 | 9/**10**/16/**32**/10 |
| D2 share (22% weight) | 11.7% | 13.0% |
| D4 share (28% weight) | 42.9% | 41.6% |
| D5 share (20% weight) | 13.0% | 13.0% |
| Primary 2.3 / 4.6 / 5.2 / 5.3 | 0 / 5 / 3 / 1 | 1 / 4 / 2 / 2 |
| Subitem evidence D2 / D4 / D5 | 11.2% / 51.5% / 9.3% | 12.3% / 49.8% / 10.0% |

**Flag for the coordinator:** with PBQ-0006 re-targeted to 2.3 as instructed, the Domain 5 *count* does not rise.
PBQ-0006 was primary 5.2, so the move from 5.2 to 5.3 is net zero. Domain 5 *evidence* rises, from PBQ-0008's new
5.3 subitems and PBQ-0058's newly mapped T1, but D5 stays below its weight. To raise the count without growing the
bank, a later round could re-target another Domain 4 PBQ to Domain 5. 4.5 already has 5 primary PBQs and touches 14.

## Dry-run test results (scratch copy with all 6 replaced and the subitems merged)

The full suite ran past a 590 s timeout in the scratch run, so the PBQ, mastery and content modules were run on
their own:

- **OK**: test_new_pbqs (15), test_b4_pbq_integrity (15), test_pbq_scoring_hardening (14), test_mastery_v5 (26),
  test_content_audit (3), test_acceptance* (13, 1 skipped).
- **Install-time follow-ups.** These are 2 expected failures. Neither is a content defect, but both need a coordinator
  change when installing:
  1. `tests/test_pbq.py::test_numeric_parsing_tolerance_and_types` uses the **old PBQ-0006 T1** (SLE/ALE numeric
     fields) as its fixture. Re-point it to another numeric PBQ, for example PBQ-0028 T1, in the same change as the
     PBQ-0006 replacement.
  2. `tests/test_codex_fixes.py::test_staged_reviewed_mapping_validates` checks the historical
     `docs/completion/mastery-repair/pbq-subitems.reviewed.json` against the live PBQs. Its entries for the 6
     replaced PBQs become stale (76 errors). Replace those entries with `pbq-improve-r1-subitems.json`, or apply the
     same merge used for `pbq_subitems.json`.

## Open points for the independent reviewer

- Technical judgements to confirm:
  - PBQ-0004 W4: is WPS push-button a breach of R4, "joined only by its documented sign-in method"?
  - PBQ-0005 'lab': self-signed C3 is accepted for a one-person, disconnected, two-week use.
  - PBQ-0006 V9 is keyed only as "Misconfiguration"; "Cloud-specific" is not offered as a choice.
  - PBQ-0006 V10 is keyed as "Malicious update"; the supply-chain mapping goes to 2.3-C18.
- PBQ-0008 T1 Q2 is keyed as "qualified" (an exception that was remediated but not retested), not "corroborated".
- Point totals changed for PBQ-0004 (8→11) and PBQ-0005 (9→13); PBQ-0006 went from 13 to 12 and PBQ-0008 from 14
  to 13. Historical attempts are not regraded (replace_pbq).
- To install, after an approving review: run one `tools/replace_pbq.py REVISION REVIEW` per PBQ, where REVISION is
  `{"pbq": pbqs[i], "subskills": subskills[pbq_id]}`. Then merge `pbq-improve-r1-subitems.json` into
  `pbq_subitems.json` (coordinator step) and run `tools/regenerate_reports.sh`.
