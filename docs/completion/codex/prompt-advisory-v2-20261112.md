ADVISORY REVIEW: this is NOT a formal mastery audit cycle and does not count toward the 18-cycle budget. You are an independent, read-only reviewer (Codex CLI, sandbox read-only). Read CLAUDE.md.
- Do NOT modify files. Do NOT read data/user/. Make no git writes.
- For probes use PYTHONPATH=src, PYTHONDONTWRITEBYTECODE=1, a /tmp SPE_DATA_DIR (or in-memory copies), and never run a content tool against the snapshot's own data directory.

Context: the previous advisory review docs/completion/codex/advisory-v1-20261112-result.md reported ADV-01..ADV-06. The implementer says all are fixed (see docs/completion/resume-checkpoint.md, last entries).

SCOPE A — verify the fixes:
1. ADV-01: content_versions.commit (ledger first, rollback of every written file on failure) used by tools/apply_revisions.py and tools/replace_pbq.py; evidence.revision_integrity's new orphan-row check (latest row per item must end at the current version). Can an orphan invalidating row still survive any failure mode short of a hard crash? Does the orphan check produce false positives on the live bank/ledger or on legitimate revert histories?
2. ADV-02/03: PBQ rows now invalidate every fingerprint form of the old version; non-invalidating PBQ rows are refused.
3. ADV-04: retired tools (CONTENT_TOOLS role "retired", including pbq_source_*, seed_content_revisions) and the registry test now covering every writing tool. Is any tool that can rewrite live items or the ledger still unclassified or unguarded? (revision_key_preserved now skips rows with a "tool" field — is that safe?)
4. ADV-05: tests/test_content_versions.py ordering/rollback/orphan/PBQ tests. Would a plausible regression pass?
5. New: content_versions.loaded_view (dict records get the loader's Question defaults before fingerprinting) and its bank-wide test; tools/apply_revisions.py format detection (exact-bytes match of indent/ensure_ascii).

SCOPE B — evidence changes NOT yet reviewed (refactor S4 slice), CYC14-02 and CYC14-04 from docs/completion/codex/cycle14-result.md:
6. evidence._excluded_own (previous_exposure/_other_between honour owner_of) and accept_rows (item-less rows now join identity grouping). Re-run the cycle-14 reproductions. Do honest production histories keep every verdict (owner Q1/Q8: production records judged correctly)? In particular honest own reveals, mock sittings (sitting tags), legacy rows without attempt_id, and exposures maps without records. Tests: tests/test_refactor_s4_ownership.py.

SCOPE C — CLI labelling: study_release.cli_banner and its single use in main.py. Is any calculation affected by the setting? Is the banner shown for exactly the experimental CLI modes?

SCOPE D — content:
7. The six applied corrections (docs/completion/content-fixes/batch-v1-2026-11-12.json; now live): check the live records equal each "after", the live ledger rows (content_revisions.json, rows with "tool": "apply_revisions") document exactly those transitions, Q3110's final wording is accurate.
8. Q0002 (src/security_plus_engine/data/questions/domain_1.json) has no content_review record. Review it as an SY0-701 item: key correctness and uniqueness, every option reason, explanation, objective/concept fit (concept 1.2-C06 Authorization in the curriculum), give-away cues. Give a verdict ACCEPT / REVISE (with exact proposed wording) / REJECT.

Write your OWN reproduction for every alleged code defect, with exact output.
Output format: each finding as "**ADV2-NN — <critical|high|medium|low> — OPEN: <title>**" with file:line (or item id), the evidence/reproduction, and a "Reachability:" line; a table of ADV-01..06 (VERIFIED-FIXED / NOT FIXED / PARTIAL); a Q0002 verdict line; a short summary; a final line "**Overall verdict: PASS**" or "**Overall verdict: FAIL**". No style findings.
