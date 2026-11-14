ADVISORY REVIEW: NOT a formal mastery audit cycle; does not count toward the 18-cycle budget. Independent, read-only reviewer (Codex CLI, sandbox read-only). Read CLAUDE.md. Do NOT modify files, do NOT read data/user/, no git writes. Probes: PYTHONPATH=src, PYTHONDONTWRITEBYTECODE=1, in-memory or /tmp copies; never run a content tool against the snapshot's data directory.

SCOPE A — verify the fixes for docs/completion/codex/advisory-v2-20261112-result.md ADV2-01..03:
1. content_versions.commit: every attempted path recorded before its write; all restores attempted (ledger last); IncompleteRecovery when any restore fails. Re-run your ADV2-01 reproductions.
2. evidence.revision_integrity orphan check: ties ordered by ledger position; rows now carry microsecond revised_at. Re-run ADV2-02 (revert and unapplied cases). Any other place where same-instant revision rows are ordered ambiguously in a way that changes a verdict?
3. tests/test_content_versions.py CommitRecoveryTests, OrphanCheckOrderingTests, ReplacePbqRecordsTests ordering/recovery test: do your two surviving mutants (rollback ledger only; PBQ content first) now fail?

SCOPE B — staged content batch docs/completion/content-fixes/batch-v2-2026-11-12.json (Q1883, Q3568, Q4557, Q6316, Q6514; findings in docs/completion/codex/advisory-content-weighted-20261112-result.md; NOT applied):
4. Each "before" byte-equal to the live record? Each "after" technically accurate for SY0-701, key still uniquely correct, no new cue or ambiguity, explanation + every option reason + selection_explanation consistent with the key? Sources accurate? For Q6514, does the added guest-escape sentence make the item trivially easy or leave option 1 defensible?
5. Display-only items must record invalidates false; Q6514 is a graded change (default true).

Write your OWN reproduction for every alleged code defect, with exact output. Output: findings as "**ADV3-NN — <critical|high|medium|low> — OPEN: <title>**" with location, evidence, "Reachability:"; a table ADV2-01..03 (VERIFIED-FIXED / NOT FIXED / PARTIAL); a per-item table (id | ACCEPT/REVISE | note); summary; final line "**Overall verdict: PASS**" or "**Overall verdict: FAIL**". No style findings.
