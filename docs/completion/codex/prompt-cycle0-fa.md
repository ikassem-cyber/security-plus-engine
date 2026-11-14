You are an independent, READ-ONLY code auditor (Codex CLI). Do not modify any file. Do not read data/user/ contents.
Repository: Security+ SY0-701 adaptive study engine (Python, src/security_plus_engine). Run Python probes with
PYTHONPATH=src and an in-memory synthetic history only; set SPE_DATA_DIR to a non-existent temp path if needed.

Verify the fixes for these previously reported defects (descriptions and repros: docs/completion/mastery-repair/final-audit.md
and docs/completion/mastery-repair/codex-ledger.md; implementer notes: docs/completion/mastery-repair/engine-notes.md §11–§12;
tests: tests/test_final_audit_fixes.py, tests/test_codex_fixes.py):
- FA-02: PBQ unselected should-not-select choices / zero-score tasks must give no positive concept evidence (repro PBQ-0007 → 4.3-C17).
- FA-03: a sure-correct answer within retention_gap_days of an earlier exposure of the same item must not count as evidence anywhere.
- FA-04: majority-"guess" mocks must not qualify for readiness.
- FA-05: spacing-guard empty step must explain itself.
- Re-check CX-1..CX-7 from codex-ledger.md are still fixed (PBQ subitem credit; spacing exhaustion & selection holds; content
  versioning / retired items; exposure independent of eligibility; shared cognitive-level accessor; abandoned-mock exposure).
Also try to find NEW ways to inflate mastery or readiness (repetition, provisional/unreviewed/retired items, PBQ blank/partial
submissions, abandoned mocks, stale evidence). Report each finding as: ID (CDX0-NN), severity (critical/high/medium/low),
file:line, exact reproduction (code you ran and its output), and whether it is VERIFIED-FIXED / NOT FIXED / NEW.
End with a summary table and an overall verdict.
