# PBQ known gaps (completion plan)

- **PBQ-0001 T2 (screened-subnet rule base):** the hidden test flows sample only part of the flow space; 166 of 512
  concrete single extra allow rules (e.g. `allow internet → mail_relay sql`, `allow web_server → internet ssh`)
  placed on top of a correct rule base still score full marks. Found 2026-11-08 by `pbq.undetected_extra_allows`
  after the independent PBQ-c1 review caught the same weakness in draft PBQ-0013. New PBQs must pass this check
  (`tools/new_pbqs.py`). Fixed — see "Closed 2026-11-08" below.

**Closed 2026-11-08:** `tools/apply_pbq0001_extension.py` applied the reviewed proposal
(`docs/completion/staged/pbq0001-fix.json`, review `docs/completion/reviews/review-pbq0001-fix.json`): 113 deny flows
(F40–F152), 7 critical pairs stated in constraint 8 and `critical_rule`, rule-2 permitted generalisation dropped,
5 permitted extra allows (public web over HTTPS) with rationale. `undetected_extra_allows` = []; reference 10/10.
Historical PBQ-0001 attempts keep their stored scores (not regraded).

- **Rule-table dilution (CLOSED 2026-11-08, PBQ scoring audit PS-04/05/06/08/10/18):** with product-of-pass-rates
  scoring, more deny flows made each non-critical mistake cheaper (a pair-wide `allow X Y any` kept 88–95% of the
  task on all six rule tables, above the 0.8 PBQ mastery fraction). Engine rule `RULE_TABLE_OVERPERMISSIVE_CAP = 0.5`
  (`pbq.py`): if any deny-expected test flow (other than `permitted_extra_allows`) is allowed, the task is capped at
  50% of its points; critical pairs still zero the task; missing required allows keep their partial credit; strict
  mode unchanged; references still full. Rationale: least privilege — an open forbidden flow must never count as
  mastery. E.g. PBQ-0001 T2 `allow user_lan db_server any` 7.6138 → 4.0 of 8. The new-PBQ gate still passes for
  all 77 live PBQs. Historical stored PBQ scores are NOT regraded. Details: `docs/pbq-framework.md`.
- **Stale source scripts:** `tools/pbq_source_*.py` no longer reproduce the live PBQ JSON (Phase 3 fixes were
  applied to the JSON directly; e.g. PBQ-0001 concept 2.5-C11 and critical pairs, PBQ-0002 item labels). Do NOT
  regenerate from them; the live JSON is authoritative. docs/pbq-framework.md updated accordingly.

- **PBQ-0016 cross-task leak (CLOSED 2026-11-08 via `tools/replace_pbq.py`, review pbq-rev3):** T2's item list (B1, B3, B4, B5, B6, B8) is exactly T1's multi-select answer
  key, and both tasks are shown on one form. Found by the PBQ-c8g reviewer; the PBQ gate now rejects this pattern
  for new PBQs (`tools/new_pbqs.py`). Fixed by the reviewed replacement (compliant rows B2/B7/B9 + "No change needed").
- **Numeric date input:** YYYYMMDD fields now also accept an ISO date (2027-02-16), which was previously graded as
  blank (`pbq._number`, test `NumericInputTests`).

- **PBQ-0042 partial cross-task hint — FIXED (entry was stale; corrected 2026-11-09 by W-APPLY):** T2 used to name
  7 rows, 5 of which were T1 answers ("select what T2 names" scored 1.57/5 on T1). The reviewed replacement
  (`docs/completion/staged/staged-pbq0042-fix.json`, review `docs/completion/reviews/review-pbq0042-fix.json`,
  batch `pbq-f0042`, logged under "replaced" in `docs/completion/installed-pbqs.json`) lists all 12 rows in T2; the
  live PBQ-0042 has 12 T1 and 12 T2 rows and `test_new_pbqs.test_every_existing_pbq_would_pass_the_gate` asserts no
  gate problems for every PBQ (defect register: Fixed).
