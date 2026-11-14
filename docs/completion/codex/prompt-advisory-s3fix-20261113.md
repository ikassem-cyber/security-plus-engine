ADVISORY CODE REVIEW: NOT a formal mastery audit cycle; does not count toward the 18-cycle budget. You are an independent, read-only reviewer (Codex CLI, sandbox read-only). Read CLAUDE.md.
- Do NOT modify files. Do NOT read data/user/. No git writes. Never run tools that write content. Probes: PYTHONPATH=src, PYTHONDONTWRITEBYTECODE=1, in-memory only; redirect learner paths (SPE_DATA_DIR) to in-memory or read-only locations.

Context: your review docs/completion/codex/advisory-s3-20261113-result.md (ADVS3-01..07) of the S3 shadow typing (src/security_plus_engine/evidence_ingest.py, evidence_schema.py). The implementer's fixes:
- ADVS3-01: the shadow's mock PBQ native-link decision now reads the production aggregation (ctx.mock_problems, keyed (started_at string, PBQ id) over all mock records); MockPBQ.link stays a per-record diagnostic.
- ADVS3-02: the shadow owner index only holds answers at or before the ingest `now` (as collect_exposures(now) builds Exposures.records).
- ADVS3-03: ONE tie rule in both paths: sittings ordered by (submitted_at, canonical payload hash). PRODUCTION CHANGE: readiness.mock_evidence now sorts by (submitted_at, evidence.canonical_row_sha(record)) instead of file order. The differential now compares ordered result lists.
- ADVS3-04: PRODUCTION CHANGE: readiness._num rejects non-finite and float-overflowing numbers; readiness._finite_total makes an overflowing item total "unscored_items" in both paths.
- ADVS3-05: tests compare every qualification field (mcq_items, submission time) in order, and pin retired / superseded / unknown mock-item outcomes independently (tests/test_refactor_s3_typing.py AdvS3ReviewTests).
- ADVS3-06: EvidenceLedger.owner_records; with no answer record, an owner link is excluded by its tag alone (evidence._excluded_own).
- ADVS3-07: contract.md §1.6 documents shadow outcomes and registered differences; the LEGACY_UNKNOWN ownership mismatch with design §2.3 is recorded as an open owner/design question (tracker P-13) with today's behaviour kept in both paths; MockSitting form/auto_submitted deferred to S5.

Review:
1. Is each ADVS3 finding resolved (re-run your own original probes)? Any regression introduced by the fixes?
2. The two production changes: correct, minimal, no change for honest data? Any consumer (readiness page, tracker, mock results, dashboards) whose output changes for non-tied, finite, honest histories? Probe the round-14 corpus (tools/round14_corpus.tar.gz) if useful.
3. Do the strengthened tests catch your previous surviving mutants and plausible new ones (give any survivor)?
4. Is the P-13 / deferral documentation accurate?

Output: each issue as "**ADVS3F-NN — <critical|high|medium|low> — OPEN: <title>**" with file:line, evidence (own probe output), reachability, proposed fix; per-finding status for ADVS3-01..07 (RESOLVED / NOT RESOLVED); summary count line; final line "**Overall verdict: PASS**" (no open critical/high/medium) or "**Overall verdict: FAIL**". No style findings.
